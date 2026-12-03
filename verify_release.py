"""Offline verification of the public payload and hosted execution excerpts."""
import csv
import json
from pathlib import Path

from benchmark.cases import ROOT
from benchmark.execution import digest, execution_cell, verify_execution
from benchmark.run import BRIEF, CHECKLIST
from benchmark.score import NUMBERS, agrees, validate
from reporting.analyze import analyze


def main():
    manifest = json.loads((ROOT / "PUBLIC_MANIFEST.json").read_text())
    for filename, expected in manifest["sha256"].items():
        if digest((ROOT / filename).read_bytes()) != expected:
            raise ValueError(f"Public release checksum mismatch: {filename}")
    if analyze() != json.loads((ROOT / "reporting/output/statistical-summary.json").read_text()):
        raise ValueError("Published aggregate results do not match the finalized review.")

    data = ROOT / "data"
    key = json.loads((data / "review-key.json").read_text())
    recovery = json.loads((ROOT / "provenance/recovered-final-answers.json").read_text())
    with (data / "review-finalized.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        rid = row["review_id"]
        link = key[rid]
        path = ROOT / "evidence" / rid
        ev = json.loads((path / "evidence.json").read_text())
        case = data / "main" / link["case"]
        meta = json.loads((case / "case.json").read_text())
        script = (path / "analysis.py").read_bytes()
        dataset = (case / "case.csv").read_bytes()
        if (ev["review_id"], ev["case"], ev["condition"]) != (rid, link["case"], link["arm"]):
            raise ValueError(f"Incorrect case or arm for {rid}")
        if digest(script) != ev["original_script_sha256"] or digest(dataset) != ev["original_csv_sha256"]:
            raise ValueError(f"Incorrect original-file hash for {rid}")
        # Reattach public placeholders for the provider identifiers removed
        # from the excerpt. These are local labels, never provider receipts.
        call = dict(ev["final_cell"], type="code_interpreter_call",
                    container_id="public-container", id="public-cell")
        response = dict(output=[call], id=rid)
        execution = verify_execution(
            response, "public-container", execution_cell("/mnt/data/case.csv"), script, dataset,
        )
        report = ev["final_answer"]
        validation = validate(dict(reported=report, execution=execution,
                                   analysis_tool_calls=ev["tool_calls"]), meta["reference"])
        if validation[0] != "review" or not agrees(
            report, {k: float(row["reported_" + k]) for k in NUMBERS}
        ):
            raise ValueError(f"Published execution, reference or report mismatch for {rid}")
        if ev["status"] != "completed" or not ev["prompt"].startswith(BRIEF):
            raise ValueError(f"Invalid response status or shared prompt for {rid}")
        if (CHECKLIST in ev["prompt"]) != (link["arm"] == "B"):
            raise ValueError(f"Prompt assignment mismatch for {rid}")
        if rid in recovery and not (
            ev["original_automated_status"] == "fail"
            and recovery[rid]["final_answer"] == report
            and recovery[rid]["response_sha256"] == ev["original_response_sha256"]
        ):
            raise ValueError(f"Recovered answer provenance mismatch for {rid}")
    print(f"Verified public checksums, published results and {len(rows)} hosted execution excerpts.")


if __name__ == "__main__":
    main()
