# ReconcileOps

A dependency-free Python reconciliation engine for comparing a ledger with a bank export and producing a searchable browser report plus JSON audit evidence. All bundled data is synthetic. This is a portfolio MVP, not a production payment system.

## Quick start (Python 3.11+)

```bash
python -m reconcileops examples/ledger.csv examples/bank.csv --out output
python -m unittest discover -s tests -v
```

Open `output/index.html` in your browser. A generated example is in `demo/`.

## Why this exists

Finance teams must find missing entries, incorrect amounts, duplicates, currency mismatches, and malformed records before closing a period. A matching total alone is not sufficient evidence that individual transactions are correct.

## Input contract

UTF-8 CSV with columns `transaction_id,currency,amount`. IDs are trimmed and case-sensitive; signed amounts use a decimal point and at most two fractional digits. USD, EUR and CRC are supported. Both inputs must use the same sign convention. Each ID must be unique per input. No currency conversion, tolerance matching, or fuzzy matching. Additional columns are ignored; malformed rows are flagged, and any identifiable malformed ID is blocked. Invalid schemas and structurally broken CSV files fail the run rather than guessing.

## Architecture

```mermaid
flowchart LR
 A[Ledger CSV] --> C[Strict parser]
 B[Bank CSV] --> C
 C --> D[Group by transaction ID]
 D --> E[Exact reconciliation rules]
 E --> F[JSON evidence]
 E --> G[Searchable HTML report]
```

- `engine.py`: parsing, decimal amounts, grouped lookup, deterministic status classification; no presentation code.
- `report.py`: escaped HTML and machine-readable JSON, atomic replacement per output file.
- `__main__.py`: command-line orchestration.
- `tests/`: unit tests for exact decimal handling, duplicates, invalid data, missing records, repeatability and HTML escaping.

The two datasets are indexed by ID, giving O(n+m) expected grouping cost and O(k log k) for sorting k distinct IDs to keep output stable. Memory is O(n+m); this MVP loads files in memory. SHA-256 fingerprints identify the exact input bytes. They do not prove data authenticity. Exceptions counts findings, not distinct transactions.

## Docker and CI

```bash
docker build -t reconcileops .
docker run --rm reconcileops examples/ledger.csv examples/bank.csv
```

For persistent output mount a writable directory owned by UID 10001 at `/app/output`. GitHub Actions configuration runs unit tests on Python 3.11–3.13. Docker and remote CI have not been executed in the authoring environment.

## Demo and validation

The bundled demo produces 2 matched IDs, 7 exception findings, 1 malformed row and 1 duplicate-ID finding. Twelve unit tests passed locally at the initial build. Reproduce them rather than treating this as independent certification.

## Limitations and next steps

No authenticated multiuser service, database, Excel importer, ledger posting, streaming ingestion or persistent run history. Each output file is replaced atomically, but the two-file report is not one transaction. For production, add a run manifest and staging directory, access controls, encrypted storage, schema versioning, database-backed reconciliation history and resource limits. Never publish real financial exports.

## Interview defense

Be ready to explain exact matching vs fuzzy matching, Decimal vs float, duplicate quarantine vs silent deduplication, exception counts, time/space complexity, atomic writes, and what happens after a malformed input or interrupted output write. This project was initially generated with AI assistance; personally review and extend it before claiming ownership of particular engineering decisions.
