"""Offline recovery cases with synthetic registrations, real files and transaction faults."""

from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class FileLogTests(unittest.TestCase):
    def test_explicit_reconciliation(self):
        with tempfile.TemporaryDirectory() as work:
            result = subprocess.run(
                ["php", str(ROOT / "tests/file_log_fixture.php"), work],
                capture_output=True, text=True, cwd=ROOT, timeout=20,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "verified")

    def test_cli_requires_explicit_mode_and_arguments(self):
        for arguments in [[], ["restore", "before", "after", "private"], ["preview", "before"]]:
            with self.subTest(arguments=arguments):
                result = subprocess.run(["php", "recovery-src/file-log.php", *arguments],
                                        capture_output=True, text=True, cwd=ROOT, timeout=10)
                self.assertEqual(result.returncode, 2)
                self.assertIn("capture PACKAGE", result.stderr)
                self.assertFalse(result.stdout)
