"""Command-line entry point for preparation, approved runs, and offline review."""
import argparse
import json
import os
import re

from .api import StopRun, usage_summary
from .cases import ROOT, prepare
from .run import run, save_recovered_script
from .execution import verify_legacy_execution
from .score import review_table, summarize
from .freeze import verify_main


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("prepare", "run", "review", "summary", "usage",
                                           "recover-script", "verify-execution", "verify-main"))
    parser.add_argument("--phase", choices=("pilot", "main"), default="pilot")
    parser.add_argument("--approve-pilot-spend", action="store_true")
    parser.add_argument("--approve-main-spend", action="store_true")
    parser.add_argument("--limit", type=int, choices=range(1, 9))
    parser.add_argument("--trial")
    args = parser.parse_args()
    root = ROOT / "artifacts"
    work = root / args.phase
    try:
        if args.action == "prepare":
            prepare(work / "cases", args.phase)
        elif args.action == "run":
            approved = args.approve_pilot_spend if args.phase == "pilot" else args.approve_main_spend
            if not approved:
                raise StopRun(f"Use --approve-{args.phase}-spend for the approved live run.")
            if not os.environ.get("OPENAI_API_KEY"):
                raise StopRun("Set OPENAI_API_KEY in the calling shell.")
            total, pilot = run(root, args.phase, limit=args.limit,
                               approve_main_spend=args.approve_main_spend)
            print(f"Conservative ledger accrual: USD {total/1e6:.4f} total, USD {pilot/1e6:.4f} pilot")
        elif args.action == "verify-main":
            print(f"Verified frozen software, protocol and {verify_main(root / 'main' / 'cases')} main trials.")
        elif args.action == "review":
            review_table(work)
        elif args.action == "usage":
            print(json.dumps(usage_summary(root, args.phase), indent=2))
        elif args.action in ("recover-script", "verify-execution"):
            if not re.fullmatch(rf"{args.phase}-[0-9]{{2}}-[AB]", args.trial or ""):
                raise StopRun("Specify an existing trial ID with --trial.")
            directory = work / "runs" / args.trial
            if args.action == "recover-script":
                save_recovered_script(directory)
                print(f"Recovered script from archived tool call for {args.trial}.")
            else:
                case_dir = work / "cases" / args.trial.rsplit("-", 1)[0]
                print(json.dumps(verify_legacy_execution(root, directory, case_dir), indent=2))
        else:
            print(json.dumps(summarize(work), indent=2))
    except (StopRun, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
