"""Command-line interface for two-source reconciliation."""
import argparse
import csv
from pathlib import Path

from .engine import reconcile
from .report import write_report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Reconcile two financial CSV exports.")
    parser.add_argument("ledger", type=Path, help="ledger CSV export")
    parser.add_argument("bank", type=Path, help="bank CSV export")
    parser.add_argument(
        "--out", type=Path, default=Path("output"), help="report directory (default: output)"
    )
    parser.add_argument(
        "--fail-on-exceptions", action="store_true",
        help="write the reports but exit 3 when they contain unresolved findings",
    )
    args = parser.parse_args(argv)
    try:
        inputs = {args.ledger.resolve(), args.bank.resolve()}
        if any(
            destination.resolve() in inputs
            or (destination.exists() and any(source.exists() and destination.samefile(source)
                                              for source in inputs))
            for destination in (args.out / "index.html", args.out / "report.json")
        ):
            raise ValueError("report paths must not overlap input files; choose another --out")
        result = reconcile(args.ledger.read_bytes(), args.bank.read_bytes())
        write_report(args.out, "ReconcileOps | Financial reconciliation", **result)
    except (OSError, RuntimeError, ValueError, csv.Error) as exc:
        parser.exit(1, f"Input/output failure: {exc}\n")
    print(result["summary"])
    print(f'Report: {args.out / "index.html"}')
    return 3 if args.fail_on_exceptions and result["summary"]["exceptions"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
