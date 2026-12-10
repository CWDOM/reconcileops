# Engineering design and verification

## Problem and contract
Reconcile independent financial CSV exports without falsely matching duplicates, malformed records or mismatched currencies. This offline tool is not a payment processor or ERP connector. Inputs require transaction_id,currency,amount; supported currencies USD/EUR/CRC and at most two fractional digits. IDs are trimmed and case-sensitive. Outputs are summary, rows, metadata in report.json and a filterable HTML report.

## Architecture and flow
reconcileops/__main__.py:main checks input/output path separation before reading files. engine.py:parse_csv validates headers and rows, indexes records by ID in a defaultdict and blocks recognizable IDs from malformed rows. reconcile walks the sorted union of IDs. Invalid IDs take priority, then duplicates, missing sources, currency/amount differences and matches. Decimal avoids binary rounding; SHA-256 fingerprints original bytes. report.py:write_report generates JSON and HTML; atomic_write flushes and replaces each artifact. Browser search changes only local visibility, not stored data. Exit 0=completed review, 3=unresolved findings with --fail-on-exceptions, 1=input/output failure.

## Architectural decisions
Hash indexes avoid quadratic nested matching. Index construction is O(n+m), ordering k distinct IDs O(k log k), with O(n+m) memory. Exact IDs are preferred over fuzzy matching because ambiguous results require review. Larger datasets could use partitioned or database joins. No backend API, users or database are implemented. SHA-256 provides provenance, not authentication. Individual artifacts are atomic, not an atomic pair.

## Regression and security
Path resolution alone does not identify hard links. The CLI now rejects a report destination sharing an input inode via Path.samefile. A regression test checks exit 1, unchanged source bytes and absence of HTML output. This is an alias-isolation safeguard found during review, not a historical production incident. Existing tests cover Decimal equality, duplicates, malformed input, deterministic output and exit codes. Report values are HTML escaped; never publish real financial data.

## Verification and delivery
Run python -m unittest discover -s tests -v and python -m reconcileops examples/ledger.csv examples/bank.csv --out output --fail-on-exceptions. The demo expects two matches and seven findings (not seven unique transactions). CI/release workflows and Dockerfile define repeatable entry points; consult actual Actions outcomes. No customer production volume is claimed.

## Interview drill
- Why Decimal? Exact supported currency precision.
- Why block malformed IDs? A valid counterpart cannot resolve ambiguous source records.
- Where does state live? Local files and in-memory indexes.
- How does the UI update? The report is immutable per run; browser filtering changes local visibility.
- How would you scale? Partitioned joins and a durable run ledger.
