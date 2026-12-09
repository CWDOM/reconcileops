import tempfile
import unittest
import json
from pathlib import Path
from reconcileops.report import write_report
class ReportTests(unittest.TestCase):
    def test_html_escaped_and_json_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            write_report(p,'Test',{'count':1},[{'value':'<img src=x onerror=alert(1)>'}],{'source':'synthetic'})
            self.assertNotIn('<img src=x', (p/'index.html').read_text())
            self.assertIn('&lt;img', (p/'index.html').read_text())
            self.assertEqual(json.loads((p/'report.json').read_text())['summary']['count'],1)
