import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import journal


class JournalIntegrityTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "journal.json"
        replacement = patch.object(journal, "journal_file", self.path)
        replacement.start()
        self.addCleanup(replacement.stop)

    def verify_copy(self, path, *options):
        verify_script = Path(journal.__file__).with_name("verify.py")
        return subprocess.run(
            [sys.executable, verify_script, path, *options],
            capture_output=True, encoding="utf-8", check=False,
        )

    def add_example(self):
        with redirect_stdout(StringIO()):
            return journal.add_event("вопрос_по_базе", "answer", "", "")

    def test_existing_chain_accepts_new_record_without_rehashing_old_record(self):
        old = {"id": 1, "category": "тест", "previous_hash": journal.GENESIS_HASH}
        old["hash"] = journal.calculate_hash(old)
        journal.save_journal([old])
        new = self.add_example()
        self.assertEqual(new["prev_hash"], old["hash"])
        self.assertEqual(journal.load_journal()[0], old)
        self.assertEqual(self.verify_copy(self.path).returncode, 0)

    def test_changed_record_is_detected_on_copy(self):
        self.add_example()
        self.add_example()
        copy = self.path.with_name("copy.json")
        events = journal.load_journal()
        events[0]["category"] = "подмена"
        journal.save_journal(events, copy)

        result = self.verify_copy(copy)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Запись №1 была изменена", result.stdout)
        self.assertEqual(self.verify_copy(self.path).returncode, 0)

    def test_missing_hash_blocks_append_and_preserves_file(self):
        self.add_example()
        events = journal.load_journal()
        del events[0]["hash"]
        journal.save_journal(events)
        damaged = self.path.read_bytes()

        with self.assertRaisesRegex(ValueError, "Запись №1"):
            self.add_example()
        self.assertEqual(self.verify_copy(self.path, "--migrate-legacy").returncode, 1)
        self.assertEqual(self.path.read_bytes(), damaged)

    def test_explicit_migration_preserves_unsigned_records(self):
        legacy = {"id": 1, "category": "тест", "action": "answer", "message": "", "response": ""}
        journal.save_journal([legacy])
        result = self.verify_copy(self.path, "--migrate-legacy")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.add_example()
        migrated = journal.load_journal()[0]
        self.assertEqual({key: migrated[key] for key in legacy}, legacy)

    def test_failed_replace_preserves_previous_file(self):
        self.add_example()
        previous = self.path.read_bytes()
        with patch.object(Path, "replace", side_effect=OSError):
            with self.assertRaises(OSError):
                self.add_example()
        self.assertEqual(self.path.read_bytes(), previous)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])
