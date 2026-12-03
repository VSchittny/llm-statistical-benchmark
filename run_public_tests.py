"""Run the frozen tests without redistributing optional third-party pilot CSVs."""
import unittest
from unittest.mock import patch

from benchmark import cases


def substitute(name):
    design = {"PlantGrowth": "independent", "sleep": "paired"}[name]
    import random
    rows, context, _ = cases.simulated(design, random.Random(123))
    return rows, design, context


def main():
    cases.ROOT.joinpath(".tmp").mkdir(exist_ok=True)
    suite = unittest.defaultTestLoader.discover(str(cases.ROOT / "tests"))
    fixtures = cases.ROOT / "data" / "public"
    if all((fixtures / name).is_file() for name in ("PlantGrowth.csv", "sleep.csv")):
        result = unittest.TextTestRunner(verbosity=2).run(suite)
    else:
        def without_optional(test):
            if isinstance(test, unittest.TestSuite):
                return unittest.TestSuite(without_optional(x) for x in test)
            if test.id().endswith(".test_references_and_repeatability"):
                # This check uses published R results for the two omitted fixtures.
                return unittest.TestSuite()
            return test

        print("Optional pilot fixtures absent: using synthetic mock fixtures and omitting one R reference check.",
              flush=True)
        with patch("benchmark.cases.public", side_effect=substitute):
            result = unittest.TextTestRunner(verbosity=2).run(without_optional(suite))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
