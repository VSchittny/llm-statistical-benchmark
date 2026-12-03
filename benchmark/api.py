"""Bounded, journaled Responses API transport. Generated scripts are only data locally."""
import hashlib
import json
import os
import re
import time
from collections import Counter
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .cases import write_json

MODEL = "gpt-6.1-terra"
BASE = "https://api.openai.com/v1"
MAX_BODY = 65536
OUTPUT_LIMIT = 5000
TOOL_LIMIT = 5
# Integer microdollars. Reserve 65,536 input tokens at up to $2.50/M,
# and up to $7.50/M for output, plus a separate $0.03/session container reserve.
TOKEN_RESERVE = 163840 + (OUTPUT_LIMIT * 15 + 1) // 2
PHASE_LIMIT = {"pilot": 3000000, "main": 20000000}
ID = re.compile(r"[A-Za-z0-9_-]{1,120}\Z")


class StopRun(RuntimeError):
    """An infrastructure or spending stop requiring reconciliation."""


class DownloadRejected(StopRun):
    """A definitive rejection of a bounded, non-billable artifact download."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise StopRun("API returned an unexpected redirect.")


def checked_id(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise StopRun("Unexpected API resource identifier.")
    return value


def response_cost(response):
    usage = response.get("usage")
    if not usage or response.get("service_tier") not in (None, "default", "standard"):
        return None
    inputs, outputs = (usage.get(key) for key in ("input_tokens", "output_tokens"))
    if any(type(value) is not int or value < 0 for value in (inputs, outputs)):
        return None
    cached = (usage.get("input_tokens_details") or {}).get("cached_tokens", 0)
    if type(cached) is not int or not 0 <= cached <= inputs:
        return None
    multiplier = 2 if inputs > 272000 else 1
    # Use $1.25/M (cache creation ceiling) for uncached inputs when
    # usage does not distinguish writes. Round charges upward.
    return ((inputs - cached) * 125 * multiplier + cached * 5 * multiplier
            + outputs * (750 if multiplier == 2 else 500) + 99) // 100


def request_body(payload=None, upload=None):
    if upload:
        filename, contents = upload
        boundary = "benchmark-" + hashlib.sha256(contents).hexdigest()
        body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
                f"filename=\"{filename}\"\r\nContent-Type: application/octet-stream\r\n\r\n"
                ).encode() + contents + f"\r\n--{boundary}--\r\n".encode()
        return body, "multipart/form-data; boundary=" + boundary
    body = None if payload is None else json.dumps(payload, allow_nan=False).encode()
    return body, "application/json"


def request_fingerprint(method, path, body):
    return hashlib.sha256(method.encode() + path.encode() + (body or b"")).hexdigest()


class Client:
    def __init__(self, ledger, phase, transport=None):
        self.ledger = ledger
        self.limit = PHASE_LIMIT[phase]
        self.phase = phase
        self.transport = transport
        self.opener = build_opener(NoRedirect)
        ledger.mkdir(parents=True, exist_ok=True)

    def request(self, method, path, body, content_type, max_bytes=None):
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            raise StopRun("Set OPENAI_API_KEY in the calling shell.")
        request = Request(BASE + path, data=body, method=method, headers={
            "Authorization": "Bearer " + key, "Content-Type": content_type,
        })
        try:
            with self.opener.open(request, timeout=300) as response:
                limit = max_bytes if max_bytes is not None else 8_000_000
                data = response.read(limit + 1)
                if max_bytes is not None and len(data) > limit:
                    raise DownloadRejected("script exceeds 30 KB")
                if len(data) > limit:
                    raise StopRun("API response exceeds archive limit.")
                if key.encode() in data:
                    raise StopRun("Credential string detected in API output.")
                return data, {"request_id": response.headers.get("x-request-id")}
        except HTTPError as error:
            if max_bytes is not None and error.code in (404, 410):
                raise DownloadRejected(f"script unavailable from container (HTTP {error.code})") from None
            raise StopRun(f"API HTTP {error.code}. Check project access or usage before resuming.") from None
        except (OSError, URLError):
            raise StopRun("API transport interrupted. Reconcile pending request before resuming.") from None

    def totals(self):
        entries = []
        for path in self.ledger.glob("*.json"):
            entry = json.loads(path.read_text())
            if entry["state"] == "pending":
                archive = self.ledger.parent / entry["archive"]
                if not archive.is_file():
                    raise StopRun("Pending request in ledger. Reconcile with provider before proceeding.")
                charge = entry["charge"]
                if not entry["raw"]:
                    result = json.loads(archive.read_text())
                    if not isinstance(result, dict) or result.get("error"):
                        raise StopRun("Pending request has an API error. Reconcile with provider.")
                    if entry["stage"]:
                        charge = response_cost(result)
                if charge is None or charge > entry["charge"]:
                    raise StopRun("Pending request usage requires provider reconciliation.")
                entry = dict(entry, state="done", charge=charge, recovered=True)
                write_json(path, entry)
            entries.append(entry)
        total = sum(entry["charge"] for entry in entries)
        pilot = sum(entry["charge"] for entry in entries if entry["phase"] == "pilot")
        return total, pilot

    def call(self, directory, name, method, path, payload=None, *, reserve=0, raw=False,
             stage=None, upload=None, max_bytes=None):
        if max_bytes is not None and (method != "GET" or not raw or reserve or stage):
            raise ValueError("Download caps apply only to raw, non-billable GET requests.")
        directory.mkdir(parents=True, exist_ok=True)
        output = directory / (name + (".bin" if raw else ".json"))
        entry_path = self.ledger / (directory.name + "-" + name + ".json")
        body, content_type = request_body(payload, upload)
        fingerprint = request_fingerprint(method, path, body)
        if entry_path.exists():
            entry = json.loads(entry_path.read_text())
            if entry["fingerprint"] != fingerprint:
                raise StopRun("Request changed on resume. Preserve the original run configuration.")
            if entry["state"] == "done" and "rejected" in entry:
                raise DownloadRejected(entry["rejected"])
            if entry["state"] != "done" or not output.exists():
                raise StopRun("Incomplete request checkpoint. Reconcile before resuming.")
            if max_bytes is not None and output.stat().st_size > max_bytes:
                raise DownloadRejected("script exceeds 30 KB")
            return output.read_bytes() if raw else json.loads(output.read_text())
        if body and len(body) > MAX_BODY:
            raise StopRun("Request exceeds input byte limit.")
        total, pilot = self.totals()
        if total + reserve > PHASE_LIMIT["main"] or (
            self.phase == "pilot" and pilot + reserve > self.limit
        ):
            raise StopRun("Request reserve would exceed the spending limit.")
        entries = list(self.ledger.glob(directory.name + "-*.json"))
        if len(entries) >= 5:
            raise StopRun("Per-run HTTP request cap reached.")
        entry = dict(state="pending", phase=self.phase, charge=reserve, fingerprint=fingerprint,
                     method=method, path=path, started_at=time.time(), stage=stage, raw=raw,
                     archive=str(output.relative_to(self.ledger.parent)))
        write_json(entry_path, entry)
        if payload is not None:
            write_json(directory / (name + "-request.json"), payload)
        try:
            if self.transport is None:
                data, metadata = self.request(method, path, body, content_type, max_bytes)
            else:
                data, metadata = self.transport(method, path, body, content_type)
            if max_bytes is not None and len(data) > max_bytes:
                raise DownloadRejected("script exceeds 30 KB")
        except DownloadRejected as error:
            write_json(entry_path, dict(entry, state="done", rejected=str(error),
                                       finished_at=time.time()))
            raise
        temp = output.with_suffix(".part")
        temp.write_bytes(data)
        temp.replace(output)
        result = data if raw else json.loads(data)
        charge = reserve
        if stage:
            observed = response_cost(result)
            if observed is None:
                write_json(entry_path, dict(entry, **metadata))
                raise StopRun("Usage or service tier unavailable. Reconcile before resuming.")
            charge = observed
        write_json(entry_path, dict(entry, state="done", charge=charge,
                                   finished_at=time.time(), **metadata))
        if charge > reserve:
            raise StopRun("Reported usage exceeded the request reserve. Review before resuming.")
        return result


def usage_summary(root, phase):
    summary = {"analysis": Counter(), "replay": Counter()}
    pending = 0
    accrued = 0
    for path in (root / "ledger").glob("*.json"):
        entry = json.loads(path.read_text())
        if entry["phase"] != phase:
            continue
        if entry["state"] != "done":
            pending += 1
            continue
        accrued += entry["charge"]
        if entry["stage"]:
            stats = summary[entry["stage"]]
            response = json.loads((root / entry["archive"]).read_text())
            usage = response["usage"]
            stats["responses"] += 1
            stats["input_tokens"] += usage["input_tokens"]
            stats["output_tokens"] += usage["output_tokens"]
            stats["cached_input_tokens"] += (usage.get("input_tokens_details") or {}).get(
                "cached_tokens", 0
            )
            stats["reasoning_tokens"] += (usage.get("output_tokens_details") or {}).get(
                "reasoning_tokens", 0
            )
            stats["model_usd_micros"] += entry["charge"]
            stats["tool_calls"] += sum(item["type"] == "code_interpreter_call"
                                       for item in response.get("output", []))
            if "finished_at" in entry:
                stats["response_wall_seconds"] += round(entry["finished_at"] - entry["started_at"])
    return dict(stages=summary, accrued_usd=accrued/1e6, pending_requests=pending)
