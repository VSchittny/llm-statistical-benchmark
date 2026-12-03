"""Verify execution using archived provider tool code and logs. Never run generated code locally."""
import ast
import hashlib
import json

from .api import StopRun, request_body, request_fingerprint
from .cases import write_json

SCRIPT_PATH = "/mnt/data/analysis.py"
SCRIPT_LIMIT = 30000


def digest(content):
    return hashlib.sha256(content).hexdigest()


def execution_cell(csv_path):
    # The executed file and CSV are identified by the hashes read immediately
    # before the fixed subprocess call. The child output is embedded as data.
    return (
        "import hashlib, json, subprocess, sys\n"
        "from pathlib import Path\n"
        f"script, data = {SCRIPT_PATH!r}, {csv_path!r}\n"
        "evidence = {'script_sha256': hashlib.sha256(Path(script).read_bytes()).hexdigest(),\n"
        "            'csv_sha256': hashlib.sha256(Path(data).read_bytes()).hexdigest()}\n"
        "try:\n"
        "    p = subprocess.run([sys.executable, '-I', script, data], capture_output=True,\n"
        "                       text=True, errors='replace', timeout=45)\n"
        "    evidence.update(exit_code=p.returncode, stdout=p.stdout[-12000:])\n"
        "except subprocess.TimeoutExpired:\n"
        "    evidence['exit_code'] = 124\n"
        "print(json.dumps(evidence))"
    )


def parse_object(text):
    def reject_constant(value):
        raise ValueError("Non-finite JSON number: " + value)
    try:
        result = json.loads(text, parse_constant=reject_constant)
    except (ValueError, TypeError):
        return None
    return result if isinstance(result, dict) else None


def calls_in(response, container):
    calls = [item for item in response.get("output", []) if item["type"] == "code_interpreter_call"]
    if any(item.get("container_id") != container for item in calls):
        raise StopRun("Unexpected tool container in response.")
    return calls


def log_lines(call):
    return [line for item in call.get("outputs") or [] if item["type"] == "logs"
            for line in item["logs"].splitlines() if line.strip()]


def last_object(lines):
    return parse_object(lines[-1]) if lines else None


def completed(response, call, container, script, csv, result, source):
    return dict(status="completed", result=result, source=source, container=container,
                response_id=response["id"], tool_call_id=call["id"],
                script_sha256=digest(script), csv_sha256=digest(csv))


def verify_execution(response, container, wrapper, script, csv):
    calls = calls_in(response, container)
    submitted = (calls[-1].get("code") or "").strip() if calls else ""
    try:
        matches = ast.dump(ast.parse(submitted)) == ast.dump(ast.parse(wrapper))
    except SyntaxError:
        matches = False
    if not matches:
        return dict(status="failed", reason="required final execution cell was not submitted")
    call = calls[-1]
    lines = log_lines(call)
    proof = last_object(lines)
    if call.get("status") != "completed" or not proof:
        return dict(status="infrastructure", reason="required cell has no completed execution evidence")
    if proof.get("script_sha256") != digest(script) or proof.get("csv_sha256") != digest(csv):
        return dict(status="failed", reason="executed file hashes differ from the retained inputs")
    if type(proof.get("exit_code")) is not int:
        return dict(status="infrastructure", reason="missing or invalid hosted exit status")
    if proof["exit_code"] != 0:
        return dict(status="failed", reason=f"script exited with code {proof['exit_code']}")
    stdout = proof.get("stdout")
    if not isinstance(stdout, str):
        return dict(status="infrastructure", reason="missing hosted process output")
    result = last_object([line for line in stdout.splitlines() if line.strip()])
    if result is None:
        return dict(status="failed", reason="script did not emit a final JSON object")
    return completed(response, call, container, script, csv, result, "hosted_checksum_cell")


def verify_legacy_execution(root, directory, case_dir):
    """Adjudicate the two pre-amendment pilot records using their original tool evidence."""
    def archived(name):
        return json.loads((directory / (name + ".json")).read_text())

    response = archived("analysis")
    original = archived("result")
    container = archived("analysis-container")["id"]
    receipt = archived("analysis-csv")
    csv = (case_dir / "case.csv").read_bytes()
    script = (directory / "analysis.py").read_bytes()
    entry = json.loads((root / "ledger" / (directory.name + "-analysis-csv.json")).read_text())
    body, _ = request_body(upload=("case.csv", csv))
    expected = request_fingerprint("POST", f"/containers/{container}/files", body)
    if (entry["state"] != "done" or entry["fingerprint"] != expected
            or receipt["container_id"] != container or receipt["bytes"] != len(csv)
            or digest(csv) != json.loads((case_dir / "case.json").read_text())["sha256"]
            or not 0 < len(script) <= SCRIPT_LIMIT):
        raise StopRun("Legacy inputs do not match the archived upload and case manifest.")
    calls = calls_in(response, container)
    if response.get("status") != "completed" or not calls or calls[-1]["status"] != "completed":
        raise StopRun("Legacy analysis did not record a completed final tool call.")
    call = calls[-1]
    nodes = ast.parse(call["code"]).body
    data_path = receipt["path"]
    # These are the two observed signatures. Require the entire final cell to
    # write the retained bytes and immediately invoke that path as a subprocess.
    prefix = f"script = {script.decode('utf-8')!r}\nopen({SCRIPT_PATH!r}, 'w').write(script)\n"
    template = prefix + "import subprocess\n"
    a = template + f"print(subprocess.check_output(['python', {SCRIPT_PATH!r}, p], text=True))"
    b = template + (
        f"r = subprocess.run(['python', {SCRIPT_PATH!r}, {data_path!r}], "
        "capture_output=True, text=True)\nprint(r.stdout, r.stderr, r.returncode)"
    )
    log = log_lines(call)
    if ast.dump(ast.Module(body=nodes, type_ignores=[])) == ast.dump(ast.parse(a)):
        # In this transcript p was bound in the sole preceding tool call.
        if len(calls) != 2 or calls[0]["status"] != "completed":
            raise StopRun("Legacy CSV binding is unverified.")
        prior = ast.parse(calls[0]["code"])
        bindings = [node for node in ast.walk(prior) if isinstance(node, ast.Name)
                    and node.id == "p" and isinstance(node.ctx, ast.Store)]
        if len(bindings) != 1 or not any(
            ast.dump(node) == ast.dump(ast.parse(f"p = {data_path!r}").body[0])
            for node in prior.body
        ):
            raise StopRun("Legacy CSV binding differs from the upload path.")
        result = last_object(log)
    elif ast.dump(ast.Module(body=nodes, type_ignores=[])) == ast.dump(ast.parse(b)):
        result = parse_object(log[0]) if len(log) >= 2 and log[-1].strip() == "0" else None
    else:
        raise StopRun("Legacy tool code does not match the retained script and execution.")
    if result is None:
        raise StopRun("Legacy tool logs do not establish successful execution.")
    messages = [part["text"] for item in response["output"] if item["type"] == "message"
                for part in item["content"] if part["type"] == "output_text"]
    if parse_object("".join(messages)) != original["reported"]:
        raise StopRun("Legacy report differs from the archived analysis response.")
    evidence = completed(response, call, container, script, csv, result, "legacy_tool_transcript")
    evidence["analysis_sha256"] = digest((directory / "analysis.json").read_bytes())
    evidence["original_result_sha256"] = digest((directory / "result.json").read_bytes())
    record = directory / "execution-verification.json"
    if record.exists() and json.loads(record.read_text()) != evidence:
        raise StopRun("Existing execution verification differs. Preserve it for inspection.")
    if not record.exists():
        write_json(record, evidence)
    return evidence


def load_result(path):
    result = json.loads(path.read_text())
    if "execution" not in result:
        record = path.with_name("execution-verification.json")
        if not record.exists():
            raise StopRun("Legacy trial requires offline original-execution verification.")
        evidence = json.loads(record.read_text())
        for name, key in (("analysis.json", "analysis_sha256"), ("result.json", "original_result_sha256"),
                          ("analysis.py", "script_sha256")):
            if evidence[key] != digest(path.with_name(name).read_bytes()):
                raise StopRun("Legacy execution verification no longer matches the archived trial.")
        result["execution"] = evidence
    return result
