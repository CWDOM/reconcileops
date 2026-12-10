import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "examples" / "ledger.csv"
BANK = ROOT / "examples" / "bank.csv"


class TestCli(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "reconcileops", *map(str, args)],
            cwd=ROOT, text=True, capture_output=True, check=False,
        )

    def test_gate_reports_findings_before_failing(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "run"
            check = self.invoke(LEDGER, BANK, "--out", output, "--fail-on-exceptions")
            self.assertEqual(check.returncode, 3, check.stderr)
            self.assertTrue((output / "index.html").is_file())
            report = json.loads((output / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["summary"]["exceptions"], 7)
            self.assertEqual(report["summary"]["matched"], 2)

    def test_gate_returns_zero_for_a_clean_reconciliation(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "run"
            clean = Path(tmp) / "clean.csv"
            clean.write_text("transaction_id,currency,amount\nTX001,USD,10.00\n", encoding="utf-8")
            check = self.invoke(clean, clean, "--out", output, "--fail-on-exceptions")
            self.assertEqual(check.returncode, 0, check.stderr)
            report = json.loads((output / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["summary"]["exceptions"], 0)

    def test_output_cannot_overwrite_an_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            source = output / "report.json"
            original = LEDGER.read_bytes()
            source.write_bytes(original)
            check = self.invoke(source, BANK, "--out", output)
            self.assertEqual(check.returncode, 1)
            self.assertIn("must not overlap", check.stderr)
            self.assertEqual(source.read_bytes(), original)
            self.assertFalse((output / "index.html").exists())

    def test_report_hard_link_to_input_is_rejected(self):
        import os
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "ledger.csv"
            original = LEDGER.read_bytes()
            source.write_bytes(original)
            try:
                os.link(source, root / "report.json")
            except OSError as exc:
                self.skipTest(f"hard links unavailable: {exc}")
            result = self.invoke(source, BANK, "--out", root)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(source.read_bytes(), original)
            self.assertFalse((root / "index.html").exists())
