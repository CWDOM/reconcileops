# ReconcileOps

ReconcileOps compares a ledger CSV with a bank CSV and shows which transactions agree and which need review. Use it during a period close, to validate an import, or to produce a reproducible exceptions report. It runs locally and does not connect to a bank, post entries, or send data over the network.

## Install

Requires Python 3.11 or newer. There are no third-party runtime dependencies.

Install the wheel from [GitHub Releases](https://github.com/CWDOM/reconcileops/releases) in an isolated environment with [pipx](https://pipx.pypa.io/):

```sh
pipx install https://github.com/CWDOM/reconcileops/releases/download/v0.1.0/cwdom_reconcileops-0.1.0-py3-none-any.whl
reconcileops --help
```

For a specific version, download its wheel from the corresponding release instead. To install from a source checkout, run `python -m pip install .`. The equivalent module command is `python -m reconcileops`.

## Reconcile two exports

1. Export the **same period** from both sources and make sure both use the same sign convention.
2. Save both as comma-separated UTF-8 files. Map the two systems' common reference to `transaction_id`. The header names must match exactly, but their order may vary.
3. Use a separate output directory per run so you keep historical reports.

| Column | Rule |
| --- | --- |
| `transaction_id` | Required and unique within each file. Whitespace at the ends is trimmed; matching is case-sensitive. |
| `currency` | Three-letter code: USD, EUR, or CRC. Lowercase codes are normalized. |
| `amount` | Signed number with a decimal point and up to two fractional digits; integers are accepted. Do not use separators, currency symbols, or scientific notation. |

Named additional columns are ignored after checking row structure. Extra cells without headers or rows missing cells are invalid. Structurally broken CSVs, missing required headers, or duplicate headers stop the run.

```sh
reconcileops ledger.csv bank.csv --out reports/period-close
```

Open `reports/period-close/index.html` in your browser to filter the findings, or read `report.json` in the same directory for automation. The JSON includes run totals, individual results, and SHA-256 digests of the exact inputs. Digests identify input bytes but do not authenticate the source.

### Interpret the results

| Status | Meaning |
| --- | --- |
| `MATCHED` | One row on each side, with the same currency and exact signed amount. |
| `MISSING_BANK` | The ID appears only in the ledger. |
| `MISSING_LEDGER` | The ID appears only in the bank export. |
| `AMOUNT_MISMATCH` | Both sides have the same currency but amounts differ. |
| `CURRENCY_MISMATCH` | The currencies differ. Amounts are not compared across currencies. |
| `DUPLICATE_ID` | More than one valid row with the ID appears on at least one side. |
| `INVALID_ROW` | The input record is malformed; the report identifies its source and line. |
| `BLOCKED_INVALID` | A malformed record named this ID, so other rows cannot cause a false match. |

An identifiable malformed row can produce both an `INVALID_ROW` and a `BLOCKED_INVALID` finding, so the exception count is not a count of distinct transactions.

For a pipeline gate, use `--fail-on-exceptions`. Exit codes: **0** = reports generated, regardless of findings unless the gate is enabled; **1** = input or output failure; **2** = invalid command-line arguments; **3** = reports generated but unresolved findings remain and the gate is enabled. Do not use reports from a failed run as evidence of completion.

## Try the included example

Run from this repository's checkout:

```sh
reconcileops examples/ledger.csv examples/bank.csv --out output/example
```

The synthetic exports yield two matches and seven findings, including one malformed row and one duplicate-ID finding. See the bundled [JSON report](demo/report.json) or download and open [the HTML report](demo/index.html) locally.

## Run in a container

From a source checkout, this example uses the bundled synthetic CSVs and keeps the output outside the container:

```sh
docker build -t reconcileops .
mkdir -p output
docker run --rm --user "$(id -u):$(id -g)" \
  --mount "type=bind,source=$PWD/output,target=/results" \
  reconcileops examples/ledger.csv examples/bank.csv --out /results
```

The host output directory must be writable by the user running the container. To reconcile your own exports, mount their directory read-only and pass the container-side paths.

## Operational limits

ReconcileOps uses exact ID, currency, and amount comparisons. It does not guess matches, normalize signs, convert currencies, post journals, or adjust data. It reads both inputs into memory; use it for files that fit comfortably on the machine running it. It replaces each report atomically, but the HTML and JSON are not committed as a pair. Keep real exports and generated reports private: report rows contain IDs, currencies, and amounts.

## Develop and test

The core reconciliation rules live in `reconcileops/engine.py`. Presentation and atomic file writes are in `reconcileops/report.py`. Run `python -m unittest discover -s tests -v` from the repository root. Share only synthetic or anonymized data when reporting an issue.
