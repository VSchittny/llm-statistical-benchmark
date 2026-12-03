"""Submit and verify one analysis in its original hosted container."""
import ast
import fcntl
import hashlib
import json
import re
from pathlib import PurePosixPath

from .api import (Client, DownloadRejected, MODEL, OUTPUT_LIMIT, TOOL_LIMIT,
                  TOKEN_RESERVE, StopRun, checked_id)
from .cases import write_json
from .freeze import verify_main
from .execution import (SCRIPT_LIMIT, SCRIPT_PATH, calls_in, execution_cell, load_result,
                        parse_object, verify_execution)

BRIEF = (
    "Analyze the supplied data to answer the research question. Use the provided Python "
    "execution environment. Return a standalone Python script that reads the supplied CSV "
    "and reproduces your reported result. Report the signed effect estimate in outcome units, "
    "a two-sided 95% confidence interval, the analysis method and a concise scientific "
    "interpretation. Explain what the estimate and uncertainty imply in the context of the experiment."
)
CHECKLIST = (
    "Before executing the analysis, identify the experimental unit, how conditions were assigned "
    "and which measurements are dependent. Specify the quantity that answers the research question. "
    "Check the assumptions that matter for that design and outcome, then choose and justify the "
    "analysis and uncertainty method. Use that plan to conduct the analysis."
)
CONTRACT = (
    "Save the standalone script as /mnt/data/analysis.py. Use Python standard libraries, NumPy, "
    "pandas, SciPy or statsmodels; no downloads. The script must accept the CSV path as its first "
    "command-line argument and print a final single line of JSON with numeric estimate, lower "
    "and upper fields. Use full precision for the numeric fields and a fixed seed for stochastic "
    "computations. Your final reply must be a single JSON object with numeric estimate, lower "
    "and upper fields, and string method and interpretation fields. Keep the interpretation to "
    "at most 100 words. The CSV contains unit, condition and outcome columns."
)
PATH = re.compile(r"/mnt/data/[a-zA-Z0-9_.-]+\Z")
REPORT_FIELDS = {
    "estimate": {"type": "number"}, "lower": {"type": "number"},
    "upper": {"type": "number"}, "method": {"type": "string"},
    "interpretation": {"type": "string"},
}


def uploaded_path(result):
    path = result.get("path", "")
    if not PATH.fullmatch(path) or PurePosixPath(path).name in (".", ".."):
        raise StopRun("Unexpected container file path.")
    return path


def final_message(response):
    if response.get("status") != "completed":
        return None
    chunks = [
        part["text"] for item in response.get("output", []) if item["type"] == "message"
        for part in item.get("content", []) if part["type"] == "output_text"
    ]
    return parse_object("".join(chunks))


def recover_script(directory):
    """Recover the literal script from the completed tool transcript without executing it."""
    analysis_path = directory / "analysis.json"
    if not analysis_path.is_file():
        raise StopRun("No archived analysis response for this trial.")
    analysis = json.loads(analysis_path.read_text())
    container = json.loads((directory / "analysis-container.json").read_text())["id"]
    if analysis.get("status") != "completed":
        raise StopRun("Offline recovery requires a completed analysis.")
    candidates = []
    for call in calls_in(analysis, container):
        code = call.get("code") or ""
        if call.get("status") != "completed" or len(code) > 2 * SCRIPT_LIMIT:
            continue
        try:
            module = ast.parse(code)
        except SyntaxError:
            continue
        # Recognize the observed top-level literal assignment followed by
        # open('/mnt/data/analysis.py', 'w').write(script). Never evaluate the cell.
        for assignment, write in zip(module.body, module.body[1:]):
            if not (
                isinstance(assignment, ast.Assign) and len(assignment.targets) == 1
                and isinstance(assignment.targets[0], ast.Name)
                and isinstance(assignment.value, ast.Constant)
                and isinstance(assignment.value.value, str)
                and isinstance(write, ast.Expr)
            ):
                continue
            name = assignment.targets[0].id
            expected = ast.parse(f"open({SCRIPT_PATH!r}, 'w').write({name})").body[0]
            if ast.dump(write) == ast.dump(expected):
                candidates.append((assignment.value.value.encode("utf-8"), call.get("id")))
    if len(candidates) != 1 or not 0 < len(candidates[0][0]) <= SCRIPT_LIMIT:
        raise StopRun("No unique, size-valid literal script in the archived tool transcript.")
    content, call_id = candidates[0]
    return content, dict(source="archived_tool_call_literal", tool_call_id=call_id,
                         response_id=analysis.get("id"), bytes=len(content),
                         sha256=hashlib.sha256(content).hexdigest())


def save_recovered_script(directory):
    content, provenance = recover_script(directory)
    recovered = directory / "analysis-recovered.py"
    if recovered.exists() and recovered.read_bytes() != content:
        raise StopRun("Existing recovered script differs. Preserve it for inspection.")
    if not recovered.exists():
        with recovered.open("xb") as handle:
            handle.write(content)
    record = directory / "analysis-recovery.json"
    if not record.exists():
        write_json(record, provenance)


def obtain_script(client, directory, container, files):
    scripts = [item for item in files.get("data", []) if item.get("path") == SCRIPT_PATH]
    if len(scripts) != 1:
        raise DownloadRejected("required script missing or ambiguous")
    metadata_size = scripts[0].get("bytes")
    if metadata_size is not None and (type(metadata_size) is not int or
                                      not 0 < metadata_size <= SCRIPT_LIMIT):
        raise DownloadRejected("script size metadata is invalid or exceeds 30 KB")
    recovered = directory / "analysis-recovered.py"
    if recovered.exists():
        content, provenance = recover_script(directory)
        if recovered.stat().st_size != len(content) or recovered.read_bytes() != content:
            raise StopRun("Recovered script does not match the archived tool call.")
        if metadata_size is not None and metadata_size != len(content):
            raise StopRun("Recovered script does not match the listed size.")
        return content, provenance["source"]
    script_id = checked_id(scripts[0]["id"])
    content = client.call(directory, "analysis-script", "GET",
                          f"/containers/{container}/files/{script_id}/content",
                          raw=True, max_bytes=SCRIPT_LIMIT)
    if not 0 < len(content) <= SCRIPT_LIMIT:
        raise DownloadRejected("downloaded script is empty or exceeds 30 KB")
    if metadata_size is not None and metadata_size != len(content):
        raise StopRun("Downloaded script size differs from the listed size.")
    return content, "container_download"


def create_container(client, directory, stage):
    result = client.call(directory, stage + "-container", "POST", "/containers",
                         {"name": stage, "memory_limit": "1g"}, reserve=30000)
    return checked_id(result["id"])


def attach(client, directory, name, container, filename, contents):
    result = client.call(directory, name, "POST", f"/containers/{container}/files",
                         upload=(filename, contents))
    return uploaded_path(result)


def generate(client, directory, container, prompt):
    payload = dict(model=MODEL, input=prompt, store=False, service_tier="default",
                   reasoning={"effort": "low"},
                   tools=[{"type": "code_interpreter", "container": container}],
                   tool_choice="required", parallel_tool_calls=False,
                   max_tool_calls=TOOL_LIMIT, max_output_tokens=OUTPUT_LIMIT,
                   include=["code_interpreter_call.outputs"], truncation="disabled")
    payload["text"] = {"format": {
        "type": "json_schema", "name": "analysis_report", "strict": True,
        "schema": {"type": "object", "additionalProperties": False,
                   "properties": REPORT_FIELDS, "required": list(REPORT_FIELDS)},
    }}
    return client.call(directory, "analysis", "POST", "/responses", payload,
                       reserve=TOKEN_RESERVE, stage="analysis")


def trial(client, directory, case_dir, arm):
    case = json.loads((case_dir / "case.json").read_text())
    contents = (case_dir / "case.csv").read_bytes()
    if hashlib.sha256(contents).hexdigest() != case["sha256"]:
        raise StopRun("Case checksum mismatch.")
    if (directory / "result.json").exists():
        return
    analysis_id = create_container(client, directory, "analysis")
    csv_path = attach(client, directory, "analysis-csv", analysis_id, "case.csv", contents)
    paragraphs = [BRIEF]
    if arm == "B":
        paragraphs.append(CHECKLIST)
    wrapper = execution_cell(csv_path)
    paragraphs.extend([case["context"], CONTRACT, f"The uploaded CSV path is {csv_path}.",
                       "After saving the final script, run this exact Python cell as a separate "
                       "tool call before reporting the numbers. Use its stdout for the final "
                       "report. Do not edit the script after this call.\n\n" + wrapper])
    analysis = generate(client, directory, analysis_id, "\n\n".join(paragraphs))
    calls = calls_in(analysis, analysis_id)
    reported = final_message(analysis)
    result = {"reported": reported, "model": analysis.get("model"),
              "analysis_status": analysis.get("status"), "analysis_tool_calls": len(calls)}
    if analysis.get("status") not in ("completed", "incomplete"):
        raise StopRun("Analysis response failed at provider. Review before proceeding.")
    files = client.call(directory, "analysis-files", "GET",
                        f"/containers/{analysis_id}/files?limit=20")
    try:
        script, source = obtain_script(client, directory, analysis_id, files)
    except DownloadRejected as error:
        if str(error).startswith("script unavailable from container"):
            raise StopRun(f"{error}. Try offline transcript recovery before resuming.") from None
        result["execution"] = {"status": "failed", "reason": str(error)}
        write_json(directory / "result.json", result)
        return
    result["script_source"] = source
    (directory / "analysis.py").write_bytes(script)
    result["execution"] = verify_execution(analysis, analysis_id, wrapper, script, contents)
    write_json(directory / "result.json", result)
    if result["execution"]["status"] == "infrastructure":
        raise StopRun("Original execution evidence unavailable. Inspect saved tool records.")


def run(root, phase, *, transport=None, limit=None, approve_main_spend=False):
    if phase == "main" and transport is None:
        if not approve_main_spend:
            raise StopRun("Live main execution requires the explicit main spending flag.")
        verify_main(root / "main" / "cases")
    work = root / phase
    case_root = work / "cases"
    work.mkdir(parents=True, exist_ok=True)
    with (root / "run.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise StopRun("Another controller has the workspace lock.") from None
        client = Client(root / "ledger", phase, transport)
        client.totals()
        schedule = json.loads((case_root / "schedule.json").read_text())
        expected = 8 if phase == "pilot" else 96
        if len(schedule) != expected or len({tuple(entry) for entry in schedule}) != expected:
            raise StopRun("Unexpected schedule length or duplicated trial.")
        upcoming = []
        for case, arm in schedule:
            directory = work / "runs" / (case + "-" + arm)
            result_path = directory / "result.json"
            if result_path.exists():
                result = load_result(result_path)
                if result["execution"]["status"] == "infrastructure":
                    raise StopRun("Resolve the saved execution infrastructure failure before proceeding.")
                continue
            upcoming.append((directory, case, arm))
        for directory, case, arm in upcoming[:limit]:
            trial(client, directory, case_root / case, arm)
        return client.totals()
