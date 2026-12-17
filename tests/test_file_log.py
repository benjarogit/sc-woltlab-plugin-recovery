"""Offline recovery cases with synthetic registrations, real files and transaction faults."""

import hashlib
import json
from pathlib import Path
import shutil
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

    def test_cli_round_trip_across_processes(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work).resolve()
            site = root / "site"
            tool = site / "recovery-tool"
            private = root / "private"
            private.mkdir(mode=0o700)
            bootstrap = tool / "lib/Recovery/Bootstrap"
            bootstrap.mkdir(parents=True)
            for path in ["file-log.php", "paths.php", "lib/Recovery/FileLog.php"]:
                shutil.copyfile(ROOT / "recovery-src" / path, tool / path)
            shutil.copyfile(ROOT / "tests/file_log_bootstrap.php", bootstrap / "Database.php")
            shutil.copyfile(ROOT / "tests/file_log_database.php", bootstrap / "file_log_database.php")

            def cli(*args, error=None):
                result = subprocess.run(["php", tool / "file-log.php", *args], cwd=root,
                                        capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, 1 if error else 0, result.stderr)
                if error:
                    self.assertFalse(result.stdout)
                    self.assertIn(error, result.stderr)
                    return
                self.assertFalse(result.stderr)
                return json.loads(result.stdout)

            def stage(files, stamp):
                rows = {}
                for name, data in files.items():
                    path = site / "demo" / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
                    rows[name] = [hashlib.sha256(data).hexdigest(), stamp]
                (root / "records.json").write_text(json.dumps(rows))

            package = "com.example.demo"
            before, failed = private / "before.json", private / "failed.json"
            stage({"Item.class.php": b"old", "same.txt": b"same"}, 1)
            original = cli("capture", package)
            before.write_text(json.dumps(original))
            stage({"Item.class.php": b"new", "same.txt": b"same", "acp/update.php": b"extra"}, 2)
            records = root / "records.json"
            interrupted_rows = json.loads(records.read_text())
            interrupted = cli("capture", package)
            self.assertNotEqual(original, interrupted)
            failed.write_text(json.dumps(interrupted))

            # Restoring the original class is a prerequisite for file-log repair.
            args = (before, failed, private)
            mismatch = "Registered files differ from the expected snapshot"
            cli("preview", *args, error=mismatch)
            (site / "demo/Item.class.php").write_bytes(b"old")
            plan = cli("preview", *args)
            self.assertEqual(plan["restore"], ["demo/Item.class.php", "demo/same.txt"])
            self.assertEqual(plan["quarantine"], "demo/acp/update.php")
            cli("restore", *args, "unconfirmed", error="Missing confirmation or transaction")
            cli("capture", package, error=mismatch)
            self.assertEqual(json.loads(records.read_text()), interrupted_rows)
            script = site / "demo/acp/update.php"
            self.assertEqual(script.read_bytes(), b"extra")
            result = cli("restore", *args, plan["confirmation"])
            self.assertEqual(result["restored"], 2)
            self.assertEqual(cli("capture", package), original)
            self.assertFalse(script.exists())
            self.assertEqual((private / result["quarantined"]).read_bytes(), b"extra")
