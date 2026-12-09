import argparse
import csv
from pathlib import Path
from .engine import reconcile
from .report import write_report

def main():
    parser = argparse.ArgumentParser(description='Reconcile two financial CSV exports.')
    parser.add_argument('ledger', type=Path)
    parser.add_argument('bank', type=Path)
    parser.add_argument('--out', type=Path, default=Path('output'))
    args = parser.parse_args()
    try:
        result = reconcile(args.ledger.read_bytes(), args.bank.read_bytes())
        write_report(args.out, 'ReconcileOps | Financial reconciliation', **result)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(1, f'Input/output failure: {exc}\n')
    print(result['summary'])
    print(f'Report: {args.out / "index.html"}')

if __name__ == '__main__':
    main()
