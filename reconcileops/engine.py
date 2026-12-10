import csv
import hashlib
import io
import re
from collections import defaultdict, Counter
from dataclasses import dataclass
from decimal import Decimal

REQUIRED = {'transaction_id', 'currency', 'amount'}
CURRENCIES = {'USD', 'EUR', 'CRC'}  # Supported input currencies use at most two decimal places.
AMOUNT = re.compile(r'-?[0-9]{1,15}(?:\.[0-9]{1,2})?\Z')

@dataclass(frozen=True)
class Record:
    transaction_id: str
    currency: str
    amount: Decimal
    line: int

def parse_csv(raw: bytes, source: str):
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
    fields = reader.fieldnames or []
    if not REQUIRED.issubset(fields) or len(fields) != len(set(fields)):
        raise ValueError(f'{source}: required unique columns: {sorted(REQUIRED)}')
    records = defaultdict(list)
    bad = []
    blocked = set()
    for row in reader:
        key = (row.get('transaction_id') or '').strip()
        currency = (row.get('currency') or '').strip().upper()
        amount = (row.get('amount') or '').strip()
        if None in row or any(v is None for v in row.values()) or not key or currency not in CURRENCIES or not AMOUNT.fullmatch(amount):
            bad.append({'transaction_id': key, 'status': 'INVALID_ROW', 'source': source, 'line': reader.line_num, 'detail': 'Missing or malformed fields'})
            if key:
                blocked.add(key)
            continue
        records[key].append(Record(key, currency, Decimal(amount), reader.line_num))
    return records, bad, blocked

def reconcile(ledger_bytes: bytes, bank_bytes: bytes) -> dict:
    ledger, bad_l, block_l = parse_csv(ledger_bytes, 'ledger')
    bank, bad_b, block_b = parse_csv(bank_bytes, 'bank')
    rows = bad_l + bad_b
    for key in sorted(ledger.keys() | bank.keys() | block_l | block_b):
        left, right = ledger.get(key, []), bank.get(key, [])
        base = {'transaction_id': key, 'ledger_rows': len(left), 'bank_rows': len(right)}
        if key in block_l or key in block_b:
            status = 'BLOCKED_INVALID'
        elif len(left) > 1 or len(right) > 1:
            status = 'DUPLICATE_ID'
        elif not left:
            status = 'MISSING_LEDGER'
        elif not right:
            status = 'MISSING_BANK'
        elif left[0].currency != right[0].currency:
            status = 'CURRENCY_MISMATCH'
        elif left[0].amount != right[0].amount:
            status = 'AMOUNT_MISMATCH'
        else:
            status = 'MATCHED'
        base.update(status=status, ledger_amount=str(left[0].amount) if len(left)==1 else '', bank_amount=str(right[0].amount) if len(right)==1 else '', ledger_currency=left[0].currency if len(left)==1 else '', bank_currency=right[0].currency if len(right)==1 else '')
        rows.append(base)
    counts = Counter(row['status'] for row in rows)
    return {'summary': {'matched': counts['MATCHED'], 'exceptions': sum(counts.values())-counts['MATCHED'], 'invalid_rows': counts['INVALID_ROW'], 'duplicate_ids': counts['DUPLICATE_ID']}, 'rows': rows, 'metadata': {'ledger_sha256': hashlib.sha256(ledger_bytes).hexdigest(), 'bank_sha256': hashlib.sha256(bank_bytes).hexdigest(), 'matching_policy': 'Exact case-sensitive transaction ID; same currency and signed amount; duplicates blocked', 'exception_count_definition': 'Includes invalid-row findings and transaction-level findings; not a count of unique transactions'}}
