import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('audit_parity', Path(__file__).with_name('audit_parity.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.row = dict(id='INPUT-01', domain='INPUT', title='Input', acceptance='Actual input test', milestone='M1', priority='required', source_categories=['LOCAL'], status='OPEN', evidence=[])

    def test_open_is_valid_but_not_checked(self):
        self.assertEqual(module.audit(self.root, dict(requirements=[self.row])), [])

    def test_unearned_completion_rejected(self):
        self.row['status'] = 'CHECKED'
        self.assertTrue(module.audit(self.root, dict(requirements=[self.row])))

    def test_duplicate_rejected(self):
        self.assertTrue(module.audit(self.root, dict(requirements=[self.row, copy.deepcopy(self.row)])))

    def test_external_evidence_rejected(self):
        with self.assertRaises(ValueError):
            module.inside(self.root, '../outside.json')

    def test_invalid_status_rejected(self):
        self.row['status'] = 'DONE'
        self.assertTrue(module.audit(self.root, dict(requirements=[self.row])))


if __name__ == '__main__':
    unittest.main()
