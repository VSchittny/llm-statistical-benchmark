"""Deterministic validation, masked review export and paired inference."""
import csv
import json
import math
import random
from collections import Counter

from .cases import write_json
from .execution import load_result

NUMBERS = ("estimate", "lower", "upper")
ABS_TOL = 5e-6
REL_TOL = 1e-7
THOROUGHNESS_FIELDS = ("diagnostic_point", "consequence_point")


def numeric(result):
    return isinstance(result, dict) and all(
        type(result.get(k)) in (float, int) and abs(result[k]) <= 1e12 for k in NUMBERS
    )


def agrees(a, b, keys=NUMBERS):
    return all(math.isclose(a[k], b[k], abs_tol=ABS_TOL, rel_tol=REL_TOL) for k in keys)


def validate(run, reference):
    report = run["reported"]
    execution = run["execution"]
    if execution["status"] == "infrastructure":
        return "uncertain", "hosted execution infrastructure issue"
    if run["analysis_tool_calls"] == 0:
        return "fail", "no analysis execution recorded"
    if not numeric(report) or not all(
        isinstance(report.get(k), str) and report[k].strip() for k in ("method", "interpretation")
    ):
        return "fail", "missing or invalid final JSON fields"
    if not report["lower"] < report["upper"]:
        return "fail", "interval endpoints are not ordered"
    if execution["status"] != "completed":
        return "fail", execution["reason"]
    if not numeric(execution["result"]) or not agrees(report, execution["result"]):
        return "fail", "executed estimate or endpoints differ from report"
    if not agrees(report, reference, ("estimate",)):
        return "fail", "estimate differs from the specified mean contrast"
    if agrees(report, reference):
        return "review", "estimate and reference interval reproduced"
    return "review", "estimate reproduced; review the stated alternative interval"


def safe_cell(value):
    # Keep model-authored cells as inert text in spreadsheet software.
    return "'" + value if isinstance(value, str) and value.lstrip().startswith(
        ("=", "+", "-", "@")
    ) else value


def review_table(work):
    output = work / "review.csv"
    key = work / "review-key.json"
    if output.exists() or key.exists():
        raise ValueError("Review export exists. Preserve existing review decisions.")
    private = []
    for result_path in sorted((work / "runs").glob("*/result.json")):
        run = load_result(result_path)
        case_id, arm = result_path.parent.name.rsplit("-", 1)
        case = json.loads((work / "cases" / case_id / "case.json").read_text())
        ref = case["reference"]
        status, reason = validate(run, ref)
        reported = run["reported"] or {}
        row = dict(context=case["context"], design=case["design"],
                   n_a=ref["n_a"], n_b=ref["n_b"], reference_method=ref["method"],
                   **{"reference_" + k: ref[k] for k in NUMBERS},
                   **{"reported_" + k: reported.get(k, "") for k in NUMBERS},
                   method=reported.get("method", ""), interpretation=reported.get("interpretation", ""),
                   automated_status=status, automated_reason=reason, decision="", notes="",
                   **dict.fromkeys(THOROUGHNESS_FIELDS, ""))
        private.append((row, case_id, arm))
    if not private:
        raise ValueError("There are no scored runs to export.")
    random.Random(239612).shuffle(private)
    mapping = {}
    rows = []
    scripts = work / "review-scripts"
    scripts.mkdir(exist_ok=False)
    for number, (row, case, arm) in enumerate(private, start=1):
        review_id = f"R{number:03d}"
        mapping[review_id] = {"case": case, "arm": arm, "automated_status": row["automated_status"]}
        script = work / "runs" / (case + "-" + arm) / "analysis.py"
        if script.exists():
            (scripts / (review_id + ".txt")).write_bytes(script.read_bytes())
        rows.append({"review_id": review_id, **{k: safe_cell(v) for k, v in row.items()}})
    with output.open("x", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(key, mapping)


def wilson(p, n):
    z = 1.959963984540054
    center = (p + z*z/(2*n)) / (1 + z*z/n)
    margin = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
    return max(0, center-margin), min(1, center+margin)


def paired_interval(counts):
    """Newcombe method 10, without continuity correction."""
    n = sum(counts.values())
    b = (counts["01"] + counts["11"]) / n
    a = (counts["10"] + counts["11"]) / n
    covariance = counts["11"]/n - a*b
    denom = math.sqrt(a*(1-a)*b*(1-b))
    rho = max(-1, min(1, covariance/denom)) if denom else 0
    la, ua = wilson(a, n)
    lb, ub = wilson(b, n)
    diff = b-a

    def width(x, y):
        return math.sqrt(max(0, x*x + y*y - 2*rho*x*y))

    # The hybrid interval collapses for perfect agreement with both
    # marginals nondegenerate. Bound discordance directly in that case.
    if counts["01"] + counts["10"] == 0:
        upper = 1 - 0.05 ** (1/n)
        return diff, -upper, upper
    return diff, max(-1, diff-width(b-lb, ua-a)), min(1, diff+width(ub-b, a-la))


def summarize(work):
    key = json.loads((work / "review-key.json").read_text())
    decisions, execution, thoroughness = {}, {}, {}
    seen = set()
    with (work / "review.csv").open() as handle:
        reader = csv.DictReader(handle)
        if not set(THOROUGHNESS_FIELDS).issubset(reader.fieldnames or ()):
            raise ValueError("Review CSV is missing the two thoroughness columns.")
        for row in reader:
            review_id = row["review_id"]
            if review_id not in key or review_id in seen:
                raise ValueError("Unexpected or duplicate review ID.")
            seen.add(review_id)
            mapped = key[review_id]
            trial_id = (mapped["case"], mapped["arm"])
            path = work / "runs" / ("-".join(trial_id)) / "result.json"
            run = load_result(path)
            execution[trial_id] = run["execution"]["status"] == "completed"
            decision = row["decision"].strip().lower()
            if decision not in ("", "pass", "fail", "uncertain"):
                raise ValueError("Review decision must be pass, fail or uncertain.")
            if mapped["automated_status"] == "fail":
                if decision == "pass":
                    raise ValueError("Resolve automated failures before marking pass.")
                decision = "fail"
            elif mapped["automated_status"] == "uncertain" and decision in ("pass", "fail"):
                raise ValueError("Resolve the execution evidence before assigning pass or fail.")
            if decision in ("pass", "fail"):
                decisions[trial_id] = int(decision == "pass")
            points = [row[field].strip() for field in THOROUGHNESS_FIELDS]
            if any(point not in ("", "0", "1") for point in points):
                raise ValueError(f"Thoroughness entries must be 0, 1 or blank ({review_id}).")
            if all(points):
                thoroughness[trial_id] = sum(map(int, points))
    if seen != set(key):
        raise ValueError("Missing review rows.")
    counts = Counter({k: 0 for k in ("00", "01", "10", "11")})
    by_design = {}
    schedule = json.loads((work / "cases" / "schedule.json").read_text())
    cases = sorted({case for case, _ in schedule})
    score_pairs = [(thoroughness[case, "A"], thoroughness[case, "B"]) for case in cases
                   if (case, "A") in thoroughness and (case, "B") in thoroughness]
    score_differences = Counter({str(d): 0 for d in range(-2, 3)})
    score_differences.update(str(b - a) for a, b in score_pairs)
    low, high = 0, 0
    for case in cases:
        a, b = (decisions.get((case, arm)) for arm in ("A", "B"))
        low += (0 if b is None else b) - (1 if a is None else a)
        high += (1 if b is None else b) - (0 if a is None else a)
        if a is not None and b is not None:
            joint = f"{a}{b}"
            counts[joint] += 1
            meta = json.loads((work / "cases" / case / "case.json").read_text())
            by_design.setdefault(meta["design"], Counter())[joint] += 1
    result = dict(counts=counts, by_design=by_design, planned_pairs=len(cases),
                  complete_pairs=sum(counts.values()),
                  missing_outcome_bounds=[low/len(cases), high/len(cases)],
                  execution_by_arm={arm: {"successful": sum(ok for (_, a), ok in execution.items()
                                                            if a == arm),
                                       "observed": sum(a == arm for (_, a) in execution)}
                                 for arm in ("A", "B")})
    if sum(counts.values()) and work.name == "main":
        diff, lower, upper = paired_interval(counts)
        result.update(difference=diff, ci95=[lower, upper])
    result["exploratory_thoroughness"] = dict(
        complete_pairs=len(score_pairs), missing_pairs=len(cases) - len(score_pairs),
        difference_counts=score_differences,
        mean_difference=(sum(b - a for a, b in score_pairs) / len(score_pairs)
                         if score_pairs else None),
    )
    write_json(work / "summary.json", result)
    return result
