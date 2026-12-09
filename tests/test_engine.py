import unittest
from reconcileops.engine import reconcile
HEADER = b'transaction_id,currency,amount\n'
def run(left='', right=''):
    return reconcile(HEADER+left.encode(), HEADER+right.encode())
def statuses(result):
    return [r['status'] for r in result['rows']]
class EngineTests(unittest.TestCase):
    def test_exact_decimal(self):
        self.assertEqual(statuses(run('x,USD,1.10\n','x,USD,1.1\n')), ['MATCHED'])
    def test_mismatch(self):
        self.assertEqual(statuses(run('x,USD,0.10\n','x,USD,0.11\n')), ['AMOUNT_MISMATCH'])
    def test_currency(self):
        self.assertEqual(statuses(run('x,USD,1\n','x,EUR,1\n')), ['CURRENCY_MISMATCH'])
    def test_missing_both_directions(self):
        self.assertEqual(statuses(run('x,USD,1\n','y,USD,1\n')), ['MISSING_BANK','MISSING_LEDGER'])
    def test_duplicate_never_matches(self):
        self.assertEqual(statuses(run('x,USD,1\nx,USD,1\n','x,USD,1\n')), ['DUPLICATE_ID'])
    def test_invalid_blocks_even_with_valid_record(self):
        self.assertEqual(statuses(run('x,USD,1\nx,USD,NaN\n','x,USD,1\n')), ['INVALID_ROW','BLOCKED_INVALID'])
    def test_bad_schema(self):
        with self.assertRaises(ValueError):
            reconcile(b'amount\n1\n',HEADER)
    def test_empty(self):
        self.assertEqual(run()['rows'], [])
    def test_repeatability(self):
        self.assertEqual(run('a,USD,1\n','a,USD,1\n'),run('a,USD,1\n','a,USD,1\n'))
    def test_negative(self):
        self.assertEqual(statuses(run('x,USD,-1\n','x,USD,1\n')), ['AMOUNT_MISMATCH'])
    def test_precision_rejected(self):
        self.assertIn('INVALID_ROW',statuses(run('x,USD,0.001\n','')))
