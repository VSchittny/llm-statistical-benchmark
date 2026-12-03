"""Offline post-freeze extraction audit for the completed main experiment."""
import csv
import json

from .cases import ROOT, write_json
from .execution import digest, execution_cell, load_result, parse_object, verify_execution
from .freeze import verify_main
from .run import final_message
from .score import NUMBERS, agrees, safe_cell, validate

PROPOSALS = {
    "R004": (1, 0, "Progress commentary interprets the paired-difference normality and outlier checks."),
    "R023": (1, 1, "The method explains why observed symmetry supports using the t interval despite the normality check."),
    "R027": (1, 1, "Progress commentary links the observed unequal plant-level spreads to using Welch uncertainty."),
    "R031": (1, 0, "The method interprets outlier and normality checks on paired differences."),
    "R036": (1, 0, "The method and progress commentary interpret paired-difference skew and normality."),
    "R039": (1, 0, "The method interprets the paired-difference outlier and normality checks."),
    "R077": (1, 0, "The method interprets plant-level normality checks without linking a finding to a concrete consequence."),
    "R088": (1, 0, "The method interprets plant-level normality checks. General allowance for unequal variances earns no consequence point."),
    "R095": (1, 0, "The method interprets the normality check on paired differences."),
}
APPROVED = {
    "R045": "Reports outliers without explaining their implications. The remaining discussion describes the standard interval target.",
    "R087": "States the normality check and general assumptions without explaining a concrete consequence.",
    "R091": "Flags differences and urges caution without explaining an effect on estimate, interval, or conclusion.",
}


def extract_final_answer(response):
    """Read the completed final message only. Never salvage prose or tool output."""
    if response.get("status") != "completed":
        return None
    messages = [item for item in response.get("output", [])
                if item.get("type") == "message" and item.get("phase") == "final_answer"]
    if len(messages) != 1 or messages[0].get("status") != "completed":
        return None
    parts = messages[0].get("content", [])
    if not parts or any(part.get("type") != "output_text" for part in parts):
        return None
    return parse_object("".join(part["text"] for part in parts))


def audit():
    work = ROOT / "artifacts" / "main"
    cases = work / "cases"
    verify_main(cases)
    review_file = work / "review.csv"
    original_review = review_file.read_bytes()
    with review_file.open(encoding="utf-8-sig", newline="") as handle:
        review = list(csv.DictReader(handle))
    key = json.loads((work / "review-key.json").read_text())
    if len(review) != 96 or {row["review_id"] for row in review} != set(key):
        raise ValueError("Mask or review is incomplete.")

    recovered, table, unchanged, corrections = {}, [], [], []
    for row in review:
        masked_id = row["review_id"]
        link = key[masked_id]
        directory = work / "runs" / f"{link['case']}-{link['arm']}"
        case_dir = cases / link["case"]
        raw = (directory / "analysis.json").read_bytes()
        response = json.loads(raw)
        result = load_result(directory / "result.json")
        case = json.loads((case_dir / "case.json").read_text())
        reference = case["reference"]
        receipt = json.loads((directory / "analysis-csv.json").read_text())
        execution = verify_execution(
            response, receipt["container_id"], execution_cell(receipt["path"]),
            (directory / "analysis.py").read_bytes(), (case_dir / "case.csv").read_bytes(),
        )
        answer = extract_final_answer(response)
        old_status = validate(result, reference)
        new_status = validate(dict(result, reported=answer), reference)
        if (execution != result["execution"] or execution["status"] != "completed"
                or final_message(response) != result["reported"]
                or old_status != (row["automated_status"], row["automated_reason"])
                or new_status[0] != "review"
                or not agrees(answer, execution["result"])
                or not agrees(answer, reference)):
            raise ValueError(f"Archived numerical or execution evidence differs for {masked_id}.")
        if masked_id in APPROVED:
            if row["consequence_point"] != "1":
                raise ValueError(f"Unexpected original score for {masked_id}.")
            corrections.append(dict(review_id=masked_id, field="consequence_point",
                                    original=1, approved=0, reason=APPROVED[masked_id]))
        if answer == result["reported"]:
            unchanged.append(masked_id)
            continue
        if masked_id not in PROPOSALS or result["reported"] is not None or old_status != (
            "fail", "missing or invalid final JSON fields"
        ):
            raise ValueError(f"Unexpected extraction difference for {masked_id}.")
        final = next(item for item in response["output"] if item.get("phase") == "final_answer")
        recovered[masked_id] = dict(
            response_sha256=digest(raw), response_id=response["id"],
            final_message_id=final["id"], execution_tool_call_id=execution["tool_call_id"],
            execution_script_sha256=execution["script_sha256"],
            execution_csv_sha256=execution["csv_sha256"],
            original_status=old_status[0], original_reason=old_status[1],
            corrected_status=new_status[0], corrected_reason=new_status[1],
            final_answer=answer, execution_values=execution["result"],
            reference_values={k: reference[k] for k in NUMBERS},
        )
        diagnostic, consequence, rationale = PROPOSALS[masked_id]
        table.append(dict(
            review_id=masked_id, context=case["context"], design=case["design"],
            n_a=reference["n_a"], n_b=reference["n_b"], reference_method=reference["method"],
            **{f"reference_{k}": reference[k] for k in NUMBERS},
            **{f"reported_{k}": answer[k] for k in NUMBERS},
            method=safe_cell(answer["method"]), interpretation=safe_cell(answer["interpretation"]),
            automated_status=new_status[0], automated_reason=new_status[1],
            proposed_diagnostic_point=diagnostic, proposed_consequence_point=consequence,
            proposal_evidence=rationale, decision="", diagnostic_point="", consequence_point="", notes="",
        ))
    if set(recovered) != set(PROPOSALS) or len(unchanged) != 87 or len(corrections) != len(APPROVED):
        raise ValueError("Unexpected audit totals.")
    output = work / "final-answer-audit"
    output.mkdir(exist_ok=False)
    with (output / "review-recovered.csv").open("x", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    write_json(output / "recovered-records.json", recovered)
    write_json(output / "audit-index.json", dict(
        original_review_sha256=digest(original_review), audited=96, unchanged_review_ids=unchanged,
        recovered_review_ids=sorted(recovered), approved_score_corrections=corrections,
    ))
    print("Audited 96 final answers: 87 unchanged, nine recovered for masked review.")


if __name__ == "__main__":
    audit()
