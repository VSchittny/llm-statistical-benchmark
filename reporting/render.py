"""Render the editable manuscript using numbers from the statistical summary."""
import json
import re
from pathlib import Path

import pymupdf as pdf

from .analyze import OUT, ROOT
from .plot import BLUE, INK, MUTED, label

SOURCE = Path(__file__).with_name("manuscript.md")
WIDTH, HEIGHT, MARGIN = 595, 842, 52
COLUMN = WIDTH - 2 * MARGIN
REPOSITORY = "https://github.com/VSchittny/llm-statistical-benchmark"
NUMBER = re.compile(r"\{\{([a-z_]+)\}\}")


def substitutions(summary):
    n = summary["planned_pairs"]
    primary, scores = summary["primary"], summary["thoroughness"]
    if primary["interval_method"] != "exact zero-discordance bound":
        raise ValueError("The manuscript requires the observed zero-discordance result.")
    counts = scores["difference_counts"]
    designs = summary["by_design"]
    costs = [summary["resource_usage"][p]["accrued_usd"] for p in ("main", "pilot")]
    lo, hi = primary["ci95"]
    components = summary["thoroughness_components"]
    return dict(
        pass_percent=f'{100*primary["pass_counts"]["A"]/n:g}',
        diagnostic_a=str(components["diagnostic_point"]["A"]),
        diagnostic_b=str(components["diagnostic_point"]["B"]),
        consequence_a=str(components["consequence_point"]["A"]),
        consequence_b=str(components["consequence_point"]["B"]),
        n_pairs=str(n), ind_n=str(designs["independent"]["planned_pairs"]),
        paired_n=str(designs["paired"]["planned_pairs"]),
        pass_a=str(primary["pass_counts"]["A"]), pass_b=str(primary["pass_counts"]["B"]),
        both_pass=str(primary["counts"]["11"]), primary_diff=f'{100*primary["difference"]:g}',
        primary_lo=f"{100*lo:.2f}", primary_hi=f"+{100*hi:.2f}", discordance_bound=f"{100*hi:.2f}",
        thorough_diff=f'{scores["mean_difference"]:.3f}',
        thorough_a=f'{scores["score_totals"]["A"]/scores["complete_pairs"]:.3f}',
        thorough_b=f'{scores["score_totals"]["B"]/scores["complete_pairs"]:.3f}',
        higher=str(counts["1"] + counts["2"]), tied=str(counts["0"]),
        lower=str(counts["-1"] + counts["-2"]),
        ind_diff=f'{designs["independent"]["thoroughness"]["mean_difference"]:.2f}',
        paired_diff=f'{designs["paired"]["thoroughness"]["mean_difference"]:.2f}',
        main_cost=f"${costs[0]:.2f}", total_cost=f"${sum(costs):.2f}",
        recovered=str(summary["recovered_final_answers"]),
    )


def paragraph(page, text, y, size=11, leading=14.6, *, font="tiro", boldfont="tibo",
              color=INK, justify=False):
    words = []
    gap = 0
    for index, segment in enumerate(text.split("**")):
        face = boldfont if index % 2 else font
        for token in re.findall(r"\s+|\S+", segment):
            if token.isspace():
                gap = pdf.get_text_length(" ", fontname=face, fontsize=size)
                continue
            width = pdf.get_text_length(token, fontname=face, fontsize=size)
            words.append((token, face, width, gap))
            gap = 0

    def write_line(line, width, y, distribute):
        if y > HEIGHT - 65:
            raise ValueError(f"Page {page.number + 1} overflow near {line[0][0]!r}.")
        gaps = sum(word[3] > 0 for word in line[1:])
        extra = (COLUMN - width) / gaps if distribute and gaps else 0
        # Keep lettering natural on exceptionally short lines.
        if extra > size * 0.32:
            extra = 0
        x = MARGIN
        for i, (token, face, word_width, space) in enumerate(line):
            if i and space:
                x += space + extra
            page.insert_text((x, y), token, fontname=face, fontsize=size, color=color)
            x += word_width

    line, used = [], 0
    for token, face, width, gap in words:
        if line and used + gap + width > COLUMN:
            # Break compound words at their own hyphens when that improves fit.
            fragments = token.split("-")
            for cut in range(len(fragments)-1, 0, -1):
                end = "-".join(fragments[:cut]) + "-"
                rest = "-".join(fragments[cut:])
                end_width = pdf.get_text_length(end, fontname=face, fontsize=size)
                if rest and used + gap + end_width <= COLUMN:
                    line.append((end, face, end_width, gap))
                    used += gap + end_width
                    token = rest
                    width = pdf.get_text_length(rest, fontname=face, fontsize=size)
                    break
            write_line(line, used, y, justify)
            line, used = [], 0
            y += leading
        used += width + (gap if line else 0)
        line.append((token, face, width, gap))
    if line:
        write_line(line, used, y, False)
    return y + leading


def render(summary, destination):
    text = NUMBER.sub(lambda m: substitutions(summary)[m[1]], SOURCE.read_text())
    pages = text.strip().split("\n===\n")
    if len(pages) != 2:
        raise ValueError("The submission must contain exactly two manuscript pages.")
    with (pdf.open() as doc, pdf.open(OUT / "paired-outcomes.pdf") as figure,
          pdf.open(OUT / "prompt-comparison.pdf") as prompts):
        doc.set_metadata({"title": pages[0].splitlines()[0].removeprefix("# "),
                          "author": pages[0].splitlines()[1].removeprefix("@ ").split(" · ")[0],
                          "subject": "University of Basel course research report"})
        for index, source in enumerate(pages, start=1):
            page = doc.new_page(width=WIDTH, height=HEIGHT)
            y = 55
            for raw in source.strip().splitlines():
                line = raw.strip()
                if not line:
                    y += 3
                elif line.startswith("# "):
                    y = paragraph(page, line[2:], y + 5, 22, 24, font="tibo")
                elif line.startswith("@ "):
                    y = paragraph(page, line[2:], y + 3, 12, 15, font="tibo")
                elif line.startswith("% "):
                    y = paragraph(page, line[2:], y, 9.5, 14, font="helv", color=MUTED)
                elif line.startswith("~ "):
                    y = paragraph(page, line[2:], y, 10, 17, font="hebo", color=BLUE) + 4
                elif line.startswith("## "):
                    y = paragraph(page, line[3:], y + 4, 13, 18, font="tibo")
                elif line.startswith("! "):
                    y = paragraph(page, line[2:], y, 9.5, 12, color=MUTED, justify=True)
                elif line in ("[[FIGURE]]", "[[PROMPTS]]"):
                    image = figure if line == "[[FIGURE]]" else prompts
                    height = image[0].rect.height
                    page.show_pdf_page(pdf.Rect(MARGIN, y-7, WIDTH-MARGIN, y-7+height), image, 0)
                    y += height + 3
                else:
                    y = paragraph(page, line, y, justify=True)
            if REPOSITORY in source:
                areas = page.search_for(REPOSITORY)
                if len(areas) != 1:
                    raise ValueError("Repository URL must occupy one linkable line.")
                page.insert_link({"kind": pdf.LINK_URI, "from": areas[0], "uri": REPOSITORY})
            page.draw_line((MARGIN, HEIGHT-52), (WIDTH-MARGIN, HEIGHT-52), color=(0.83, 0.86, 0.88), width=0.6)
            label(page, MARGIN, HEIGHT-36, "Understanding Large Language Models", 8, color=MUTED)
            label(page, WIDTH-MARGIN-14, HEIGHT-36, f"{index}/2", 8, color=MUTED)
        doc.save(destination, deflate=True, no_new_id=True)


def main():
    summary = json.loads((OUT / "statistical-summary.json").read_text())
    output = OUT / "submission.pdf"
    render(summary, output)
    with pdf.open(output) as doc:
        assert doc.page_count == 2
        inspect_dir = ROOT / ".tmp" / "report-preview"
        inspect_dir.mkdir(parents=True, exist_ok=True)
        for number, page in enumerate(doc, start=1):
            page.get_pixmap(matrix=pdf.Matrix(1.5, 1.5), alpha=False).save(inspect_dir / f"page-{number}.png")


if __name__ == "__main__":
    main()
