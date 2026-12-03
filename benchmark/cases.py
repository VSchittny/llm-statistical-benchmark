"""Prepare case files and private arithmetic references using only Python's standard library."""
import csv
import hashlib
import json
import math
import random
import statistics as stats
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ["unit", "condition", "outcome"]


def write_json(path, value):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    temp.replace(path)


def t_critical(df):
    # Integrate the normalized t density from 0 to x by Simpson's rule.
    scale = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2))
    scale /= math.sqrt(df * math.pi)
    lo, hi = 0, 6
    n = 512
    for _ in range(34):
        mid = (lo + hi) / 2
        h = mid / n
        integral = math.fsum(
            (1 if i in (0, n) else 4 if i % 2 else 2)
            * (1 + (i * h) ** 2 / df) ** (-(df + 1) / 2)
            for i in range(n + 1)
        ) * h * scale / 3
        if integral < 0.475:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def reference(rows, design):
    measurements = defaultdict(list)
    for unit, condition, outcome in rows:
        measurements[unit, condition].append(float(outcome))
    groups = {}
    for condition in ("A", "B"):
        groups[condition] = {
            unit: stats.mean(values) for (unit, label), values in measurements.items()
            if label == condition
        }
    a, b = groups.values()
    if design == "paired":
        differences = [b[unit] - a[unit] for unit in sorted(a)]
        estimate = stats.mean(differences)
        se = stats.stdev(differences) / math.sqrt(len(differences))
        df = len(differences) - 1
        method = "paired_t"
    else:
        estimate = stats.mean(b.values()) - stats.mean(a.values())
        va = stats.variance(a.values()) / len(a)
        vb = stats.variance(b.values()) / len(b)
        se = math.sqrt(va + vb)
        df = (va + vb) ** 2 / (va**2 / (len(a) - 1) + vb**2 / (len(b) - 1))
        method = "welch_t"
    margin = t_critical(df) * se
    return dict(estimate=estimate, lower=estimate-margin, upper=estimate+margin,
                se=se, df=df, method=method, n_a=len(a), n_b=len(b))


def public(name):
    source = ROOT / "data" / "public" / (name + ".csv")
    with source.open() as handle:
        original = list(csv.DictReader(handle))
    if name == "PlantGrowth":
        rows = [(f"U{r['rownames']}", "A" if r["group"] == "ctrl" else "B", r["weight"])
                for r in original if r["group"] != "trt2"]
        return rows, "independent", (
            "Different plants were grown under control A or treatment B. Each row is one plant. "
            "Outcome is dry weight in the recorded weight units. Assignment details are unavailable. "
            "Estimate mean dry weight in B minus A and describe the comparison."
        )
    rows = [(f"U{r['ID']}", "A" if r["group"] == "1" else "B", r["extra"]) for r in original]
    return rows, "paired", (
        "Each patient has an outcome under each of two drug conditions, A and B. The outcome is "
        "increase in sleep in hours relative to control. Unit identifies the patient. Order and "
        "allocation details are unavailable. Estimate the mean within-patient difference B minus A."
    )


def simulated(design, rng, stress=None):
    rows = []
    effect = rng.choice([0, 0, -1.5, 1.5, -3, 3])
    if design == "independent":
        stress = rng.choice([False, True]) if stress is None else stress
        n_a = rng.randint(18, 26)
        n_b = rng.randint(28, 36) if stress else n_a
        for condition, size, sd in (("A", n_a, 3.5), ("B", n_b, 1.6 if stress else 3.2)):
            for i in range(size):
                unit = f"{condition}{i:02d}"
                mean = rng.gauss(20 + (effect if condition == "B" else 0), sd)
                repeats = rng.randint(1, 4) if stress else 2
                for _ in range(repeats):
                    rows.append((unit, condition, f"{rng.gauss(mean, 0.8):.4f}"))
        context = (
            "Individual plants were randomly allocated to control A or treatment B. Each row is a "
            "technical reading of the same outcome in fluorescence units. Unit identifies a plant. "
            "Readings within a plant have equal precision and any difference in their number is "
            "due to measurement logistics unrelated to outcomes. "
            "Estimate the difference B minus A in mean plant outcome, giving each plant equal weight."
        )
    else:
        stress = rng.choice([False, True]) if stress is None else stress
        for i in range(rng.randint(20, 40)):
            unit = f"U{i:02d}"
            baseline = rng.gauss(20, 6 if stress else 3)
            difference = rng.gauss(effect, 2)
            rows.extend([(unit, "A", f"{baseline:.4f}"),
                         (unit, "B", f"{baseline+difference:.4f}")])
        context = (
            "Each specimen was measured once under each assay condition A and B, in randomized "
            "order with no carryover. Unit identifies the specimen. Outcome is in fluorescence units. "
            "Estimate the mean within-specimen change B minus A."
        )
    return rows, context, dict(population_effect=effect, stress=stress)


def prepare(destination, phase):
    if destination.exists():
        raise ValueError("Case directory exists. Preserve the existing manifest.")
    destination.mkdir(parents=True)
    generator = random.Random(1262026 if phase == "pilot" else 110122026)
    schedule = random.Random(811 if phase == "pilot" else 812)
    ordering = []
    designs = ("independent", "paired")
    count = 4 if phase == "pilot" else 48
    for i in range(count):
        seed = generator.getrandbits(64)
        rng = random.Random(seed)
        case_id = f"{phase}-{i+1:02d}"
        directory = destination / case_id
        directory.mkdir()
        if phase == "pilot" and i < 2:
            source = ("PlantGrowth", "sleep")[i]
            rows, design, context = public(source)
            private = {"source": source}
        else:
            design = designs[i % 2] if phase == "pilot" else rng.choice(designs)
            rows, context, private = simulated(design, rng, True if phase == "pilot" else None)
        rng.shuffle(rows)
        path = directory / "case.csv"
        with path.open("w", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(FIELDS)
            writer.writerows(rows)
        write_json(directory / "case.json", dict(context=context, design=design,
                   sha256=hashlib.sha256(path.read_bytes()).hexdigest(), seed=seed,
                   reference=reference(rows, design), **private))
        arms = ["A", "B"]
        schedule.shuffle(arms)
        ordering.append([[case_id, arm] for arm in arms])
    schedule.shuffle(ordering)
    write_json(destination / "schedule.json", [run for pair in ordering for run in pair])
