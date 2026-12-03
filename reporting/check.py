"""Check the published numbers, vector figure, and final two-page PDF offline."""
import json
import math

import pymupdf as pdf

from .analyze import OUT, analyze
from .render import REPOSITORY, substitutions
from .plot import prompt_excerpts
from benchmark.run import BRIEF, CHECKLIST


def main():
    summary = json.loads((OUT / "statistical-summary.json").read_text())
    assert summary == analyze(), "Saved summary differs from the approved review and ledger."
    primary = summary["primary"]
    bound = -math.expm1(math.log(0.05) / primary["complete_pairs"])
    assert primary["difference"] == 0
    assert primary["counts"]["11"] == summary["planned_pairs"] == 48
    assert all(math.isclose(x, y) for x, y in zip(primary["ci95"], [-bound, bound]))
    exploratory = summary["thoroughness"]
    differences = exploratory["difference_counts"]
    n = sum(differences.values())
    assert n == exploratory["complete_pairs"] == 48
    assert exploratory["mean_difference"] == sum(int(k)*v for k, v in differences.items()) / n
    numbers = substitutions(summary)
    with pdf.open(OUT / "paired-outcomes.pdf") as figure:
        assert figure.page_count == 1
        fig_text = figure[0].get_text().splitlines()
        assert all(str(count) in fig_text for count in differences.values())
    components = summary["thoroughness_components"]
    for arm, score in exploratory["score_totals"].items():
        assert sum(component[arm] for component in components.values()) == score
    context, brief, checklist = prompt_excerpts()
    assert brief in BRIEF
    assert all(part in CHECKLIST for part in checklist.split(" [...] "))
    with pdf.open(OUT / "prompt-comparison.pdf") as prompts:
        assert prompts.page_count == 1
        prompt_text = " ".join(prompts[0].get_text().split())
        assert all(excerpt in prompt_text for excerpt in (context, brief, checklist))
        assert "Shared by both conditions" in prompt_text
    with pdf.open(OUT / "submission.pdf") as doc:
        assert doc.page_count == 2
        assert doc[0].get_links() == []
        assert [link["uri"] for link in doc[1].get_links()] == [REPOSITORY]
        manuscript = " ".join(" ".join(p.get_text().split()) for p in doc)
        assert doc.metadata["author"] == "Valentin Schittny"
        assert doc.metadata["title"] == (
            "Structured prompting improves analytical thoroughness without changing observed "
            "statistical validity in an LLM benchmark"
        )
        expected = [
            f'{numbers["pass_a"]}/{numbers["n_pairs"]} and {numbers["pass_b"]}/{numbers["n_pairs"]}',
            f'95% interval {numbers["primary_lo"]} to {numbers["primary_hi"]}',
            f'{numbers["thorough_diff"]} points',
            f'higher in {numbers["higher"]} pairs, tied in {numbers["tied"]} and scored lower in {numbers["lower"]}',
            f'in {numbers["diagnostic_b"]} structured and {numbers["diagnostic_a"]} minimal analyses',
            f'in {numbers["consequence_b"]} structured and {numbers["consequence_a"]} minimal analyses',
            f'Observed validity was {numbers["pass_percent"]}% in both conditions',
            f'probability of discordance was {numbers["discordance_bound"]}%',
            f'({numbers["ind_n"]} and {numbers["paired_n"]} realized)',
            f'flagged {numbers["recovered"]} valid responses',
            "Developed in collaboration with OpenAI Codex and ChatGPT",
            f"Code and data availability. {REPOSITORY}",
        ]
        for phrase in expected:
            assert phrase in manuscript, f"Expected report wording missing: {phrase}"
        assert "57 minutes" not in manuscript
    print("Verified finalized analysis, figure, reported numbers and two-page limit.")


if __name__ == "__main__":
    main()
