"""Apply the frozen paired analysis to the approved post-adjudication review."""
import csv
import json
from collections import Counter, defaultdict

from benchmark.cases import ROOT, write_json
from benchmark.execution import digest
from benchmark.freeze import verify_main
from benchmark.score import paired_interval

MAIN = ROOT / "data" / "main"
AUDIT = ROOT / "provenance"
OUT = ROOT / "reporting" / "output"


def summarize_pairs(pairs):
    primary = Counter({k: 0 for k in ("00", "01", "10", "11")})
    scores = Counter({str(k): 0 for k in range(-2, 3)})
    secondary_n = primary_n = 0
    pass_counts = Counter({"A": 0, "B": 0})
    score_totals = Counter({"A": 0, "B": 0})
    for a, b in pairs:
        if all(r["decision"] in ("pass", "fail") for r in (a, b)):
            x, y = (int(r["decision"] == "pass") for r in (a, b))
            primary[f"{x}{y}"] += 1
            primary_n += 1
            pass_counts.update(A=x, B=y)
        entries = [r[k] for r in (a, b) for k in ("diagnostic_point", "consequence_point")]
        if all(value in ("0", "1") for value in entries):
            x, y = map(sum, (map(int, entries[:2]), map(int, entries[2:])))
            scores[str(y - x)] += 1
            score_totals.update(A=x, B=y)
            secondary_n += 1
    return dict(planned_pairs=len(pairs), primary=dict(complete_pairs=primary_n, counts=primary,
                                                       pass_counts=pass_counts),
                thoroughness=dict(complete_pairs=secondary_n, missing_pairs=len(pairs)-secondary_n,
                                  difference_counts=scores,
                                  score_totals=score_totals,
                                  mean_difference=(sum(int(k)*v for k, v in scores.items()) /
                                                   secondary_n if secondary_n else None)))


def analyze():
    verify_main(MAIN)
    review = ROOT / "data" / "review-finalized.csv"
    provenance = json.loads((AUDIT / "adjudication.json").read_text())
    if digest(review.read_bytes()) != provenance["finalized_review_sha256"]:
        raise ValueError("Approved final review checksum mismatch.")
    key = json.loads((ROOT / "data" / "review-key.json").read_text())
    schedule = json.loads((MAIN / "schedule.json").read_text())
    cases = {case for case, _ in schedule}
    grouped = defaultdict(dict)
    with review.open(newline="", encoding="utf-8-sig") as handle:
        seen = set()
        for row in csv.DictReader(handle):
            rid = row["review_id"]
            meta = key[rid]
            case, arm = meta["case"], meta["arm"]
            if rid in seen or case not in cases or arm in grouped[case]:
                raise ValueError("Duplicate review ID, duplicate trial, or non-main case.")
            seen.add(rid)
            if (row["decision"] not in ("pass", "fail") or
                    any(row[k] not in ("0", "1")
                        for k in ("diagnostic_point", "consequence_point"))):
                raise ValueError("Final approved reviews must contain complete scores.")
            grouped[case][arm] = row
    if seen != set(key) or len(seen) != 96 or set(grouped) != cases:
        raise ValueError("Incomplete review or main schedule.")
    pairs = []
    designs = defaultdict(list)
    for case in sorted(grouped):
        a, b = (grouped[case][arm] for arm in ("A", "B"))
        if a["design"] != b["design"] or not all(
            r["automated_status"] == "review" for r in (a, b)
        ):
            raise ValueError("An approved pair has inconsistent design or automation status.")
        pairs.append((a, b))
        designs[a["design"]].append((a, b))
    result = summarize_pairs(pairs)
    primary = result["primary"]
    difference, lower, upper = paired_interval(primary["counts"])
    zero = primary["counts"]["01"] + primary["counts"]["10"] == 0
    primary.update(difference=difference, ci95=[lower, upper],
                   interval_method="exact zero-discordance bound" if zero else "Newcombe method 10")
    result["thoroughness_components"] = {
        field: {arm: sum(int(grouped[case][arm][field]) for case in cases)
                for arm in ("A", "B")}
        for field in ("diagnostic_point", "consequence_point")
    }
    result.update(by_design={k: summarize_pairs(v) for k, v in sorted(designs.items())},
                  resource_usage=json.loads((ROOT / "data" / "resource-usage.json").read_text()),
                  recovered_final_answers=len(json.loads((AUDIT / "recovered-final-answers.json").read_text())),
                  finalized_review_sha256=provenance["finalized_review_sha256"],
                  condition_labels={"A": "Minimal", "B": "Structured"})
    return result


def main():
    OUT.mkdir(exist_ok=True)
    result = analyze()
    write_json(OUT / "statistical-summary.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
