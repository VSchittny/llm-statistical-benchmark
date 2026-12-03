"""Draw the paired outcomes as a compact, vector, two-panel PDF figure."""
import json

import pymupdf as pdf

from benchmark.run import BRIEF, CHECKLIST

from .analyze import MAIN, OUT

INK = (0.10, 0.16, 0.21)
MUTED = (0.33, 0.39, 0.43)
GRID = (0.87, 0.90, 0.92)
BLUE = (0.08, 0.34, 0.53)


def label(page, x, y, text, size=9, *, color=INK, centered=False, bold=False):
    font = "hebo" if bold else "helv"
    if centered:
        x -= pdf.get_text_length(text, fontname=font, fontsize=size) / 2
    page.insert_text((x, y), text, fontname=font, fontsize=size, color=color)


def plot(summary, path):
    with pdf.open() as doc:
        page = doc.new_page(width=491, height=155)
        label(page, 0, 12, "A   Primary validity", 11, bold=True)
        label(page, 251, 12, "B   Exploratory thoroughness", 11, bold=True)
        label(page, 0, 28, "Paired difference with 95% interval", 10, color=MUTED)
        label(page, 251, 28, "Cases by paired score difference", 10, color=MUTED)
        p = summary["primary"]
        lo, hi = [100 * v for v in p["ci95"]]
        estimate = 100 * p["difference"]
        extent = max(8, 2 * (int(max(abs(lo), abs(hi)) / 2) + 1))

        def px(value):
            return 20 + 190 * (value + extent) / (2 * extent)

        page.draw_line((px(0), 42), (px(0), 104), color=GRID, dashes="[3 3] 0")
        page.draw_line((px(lo), 70), (px(hi), 70), color=BLUE, width=2)
        for value in (lo, hi):
            page.draw_line((px(value), 65), (px(value), 75), color=BLUE, width=1.4)
        page.draw_circle((px(estimate), 70), 4, color=BLUE, fill=BLUE)
        page.draw_line((20, 104), (210, 104), color=MUTED, width=0.6)
        for value in (-extent, -extent / 2, 0, extent / 2, extent):
            page.draw_line((px(value), 104), (px(value), 108), color=MUTED, width=0.6)
            label(page, px(value), 121, f"{value:g}", 9, centered=True)
        label(page, 115, 143, "Structured minus minimal (percentage points)", 9, centered=True)

        counts = summary["thoroughness"]["difference_counts"]
        top = max(40, 10 * ((max(counts.values()) + 9) // 10))
        for value in range(0, top + 1, 10):
            y = 104 - 65 * value / top
            page.draw_line((274, y), (484, y), color=MUTED if not value else GRID, width=0.6)
            label(page, 263, y + 3, str(value), 8, centered=True)
        for i, delta in enumerate(range(-2, 3)):
            x = 295 + 42 * i
            count = counts[str(delta)]
            y = 104 - 65 * count / top
            if count:
                page.draw_rect((x - 11, y, x + 11, 104), color=BLUE, fill=BLUE, width=0)
            label(page, x, y - 4, str(count), 9, centered=True, bold=True)
            label(page, x, 121, f"{delta:+d}" if delta else "0", 9, centered=True)
        label(page, 379, 143, "Structured minus minimal (points)", 9, centered=True)
        doc.save(path, deflate=True, no_new_id=True)


def prompt_excerpts():
    case = next(json.loads(path.read_text())["context"]
                for path in sorted(MAIN.glob("main-*/case.json"))
                if json.loads(path.read_text())["design"] == "paired")
    return (case.split(". ")[0] + ".",
            BRIEF[BRIEF.index("Report the signed"):BRIEF.index(" Explain what")],
            CHECKLIST.split(". ")[0] + ". [...] " + CHECKLIST.split(". ")[2] + ".")


def prompt_comparison(path):
    context, brief, checklist = prompt_excerpts()
    with pdf.open() as doc:
        page = doc.new_page(width=491, height=169)
        shared = pdf.Rect(0, 0, 491, 63)
        page.draw_rect(shared, color=None, fill=(0.95, 0.96, 0.97))
        label(page, 8, 13, "Shared by both conditions  |  same CSV, case and analysis brief", 10, bold=True)
        shared_text = f'"{context}"\n"{brief}"'
        if page.insert_textbox(pdf.Rect(8, 19, 483, 62), shared_text, fontname="helv",
                               fontsize=9.1, color=INK, lineheight=1.16) < 0:
            raise ValueError("Shared prompt text overflows.")
        for x, heading in ((0, "A   Minimal guidance"), (251, "B   Structured guidance")):
            label(page, x+8, 82, heading, 11, bold=True)
            page.draw_line((x, 88), (x+240, 88), color=GRID, width=0.7)
        label(page, 8, 105, "Shared prompt only", 9)
        card = pdf.Rect(251, 92, 491, 169)
        page.draw_rect(card, color=None, fill=(0.92, 0.95, 0.98))
        page.draw_line((251, 92), (251, 169), color=BLUE, width=2)
        label(page, 259, 105, "Additional methodological checklist", 9, color=BLUE, bold=True)
        if page.insert_textbox(pdf.Rect(259, 110, 483, 169), f'"{checklist}"', fontname="helv",
                               fontsize=8.6, color=INK, lineheight=1.13) < 0:
            raise ValueError("Checklist excerpt overflows.")
        doc.save(path, deflate=True, no_new_id=True)


def main():
    plot(json.loads((OUT / "statistical-summary.json").read_text()), OUT / "paired-outcomes.pdf")
    prompt_comparison(OUT / "prompt-comparison.pdf")


if __name__ == "__main__":
    main()
