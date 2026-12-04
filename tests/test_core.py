import copy
import tempfile
import unittest
from pathlib import Path
from agentflow.core import *

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'report.txt').write_text('Example output', encoding='utf-8')
        self.m = build_manifest(self.root, 'demo-001', 'reviewer', 'review',
                                ['report.txt'], {'accuracy': 'pass', 'format': 'pass'})
    def test_valid(self):
        self.assertTrue(gate(self.m, self.root, ['accuracy']))
    def test_tampering(self):
        (self.root / 'report.txt').write_text('changed')
        with self.assertRaises(ValidationError): validate_manifest(self.m, self.root)
    def test_missing(self):
        (self.root / 'report.txt').unlink()
        with self.assertRaises(ValidationError): validate_manifest(self.m, self.root)
    def test_traversal(self):
        for path in ('../secret', '/etc/passwd', 'a/../report.txt', 'C:/secret', './report.txt'):
            with self.subTest(path=path), self.assertRaises(ValidationError): artifact_path(self.root, path)
    def test_symlink(self):
        (self.root / 'alias').symlink_to(self.root / 'report.txt')
        with self.assertRaises(ValidationError): artifact_path(self.root, 'alias')
    def test_duplicate(self):
        self.m['artifacts'].append(self.m['artifacts'][0])
        with self.assertRaises(ValidationError): validate_manifest(self.m, self.root)
    def test_pending(self):
        self.m['checks']['accuracy'] = 'pending'
        with self.assertRaises(ValidationError): gate(self.m, self.root)
    def test_failed(self):
        self.m['checks']['accuracy'] = 'fail'
        with self.assertRaises(ValidationError): gate(self.m, self.root)
    def test_missing_check(self):
        with self.assertRaises(ValidationError): gate(self.m, self.root, ['security'])
    def test_wrong_stage(self):
        self.m['stage'] = 'build'
        with self.assertRaises(ValidationError): gate(self.m, self.root)
    def test_transition(self):
        n = copy.deepcopy(self.m); n.update(stage='ready', agent='publisher')
        self.assertTrue(verify_transition(self.m, n, self.root))
    def test_same_agent(self):
        n = copy.deepcopy(self.m); n['stage'] = 'ready'
        with self.assertRaises(ValidationError): verify_transition(self.m, n, self.root)
    def test_wrong_run(self):
        n = copy.deepcopy(self.m); n.update(stage='ready', agent='publisher', run_id='another')
        with self.assertRaises(ValidationError): verify_transition(self.m, n, self.root)
    def test_skipped_stage(self):
        n = copy.deepcopy(self.m); n.update(stage='ready', agent='publisher'); self.m['stage'] = 'build'
        with self.assertRaises(ValidationError): verify_transition(self.m, n, self.root)
    def test_reviewed_artifacts_changed(self):
        (self.root / 'extra.txt').write_text('extra')
        n = build_manifest(self.root, 'demo-001', 'publisher', 'ready', ['extra.txt'], {'accuracy':'pass','format':'pass'})
        with self.assertRaises(ValidationError): verify_transition(self.m, n, self.root)
    def test_no_overwrite(self):
        path = self.root / 'manifest.json'; write_manifest(path, self.m)
        with self.assertRaises(FileExistsError): write_manifest(path, self.m)
    def test_invalid_check(self):
        self.m['checks']['accuracy'] = ['pass']
        with self.assertRaises(ValidationError): validate_manifest(self.m, self.root)
    def test_roundtrip(self):
        path = self.root / 'manifest.json'; write_manifest(path, self.m)
        self.assertEqual(read_manifest(path), self.m)

if __name__ == '__main__': unittest.main()
