"""Verify the approved software and inputs before dispatching main trials."""
import hashlib
import json
import sys

from .api import StopRun
from .cases import ROOT


def verify_main(case_dir):
    freeze = json.loads((ROOT / "MAIN_FREEZE.json").read_text())
    if list(sys.version_info[:3]) != freeze["python"]:
        raise StopRun("Use the Python version recorded in MAIN_FREEZE.json.")
    for base, hashes in ((ROOT, freeze["software_and_protocol"]), (case_dir, freeze["cases"])):
        for name, expected in hashes.items():
            path = base / name
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise StopRun(f"Frozen file missing or changed: {name}.")
    schedule = json.loads((case_dir / "schedule.json").read_text())
    expected_pairs = {(f"main-{i:02d}", arm) for i in range(1, 49) for arm in ("A", "B")}
    if len(schedule) != 96 or {tuple(entry) for entry in schedule} != expected_pairs:
        raise StopRun("Frozen schedule does not contain exactly 48 distinct main pairs.")
    return len(schedule)
