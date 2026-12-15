"""Command line: cartwise-validate <path> <dataset> [--fail-on-warnings]."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from cartwise_validator.checks import validate


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="cartwise-validate", description="Validate a Cartwise landing file.")
    p.add_argument("path", help="File, or a folder to check every file in it")
    p.add_argument("dataset", help="Dataset name from rules.json, such as orders or clickstream")
    p.add_argument("--fail-on-warnings", action="store_true", help="Treat warnings as errors")
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    target = Path(args.path)
    files = sorted(f for f in target.iterdir() if f.is_file()) if target.is_dir() else [target]

    failed = False
    reports = []
    for f in files:
        result = validate(f, args.dataset)
        report = result.to_dict()
        if args.fail_on_warnings and result.warnings:
            report["status"] = "FAIL"
        failed = failed or report["status"] == "FAIL"
        reports.append(report)

    print(json.dumps(reports[0] if len(reports) == 1 else reports, indent=2))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
