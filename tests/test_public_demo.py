import subprocess
import sys
import unittest
from pathlib import Path


class PublicDemoTests(unittest.TestCase):
    def test_demo_checks_handoff_and_rejects_same_size_edit(self):
        repo = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, "examples/quick_demo.py"],
            cwd=repo, capture_output=True, text=True, check=False, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "PASS: research -> build -> review -> ready",
            "BLOCKED: report.txt changed after review",
        ])
