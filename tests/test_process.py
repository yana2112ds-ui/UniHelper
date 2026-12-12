import csv
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import journal
from report import export_activity, generate_report


class ProcessLogTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        replacement = patch.object(journal, "journal_file", self.root / "journal.json")
        replacement.start()
        self.addCleanup(replacement.stop)
        self.start = datetime(2026, 12, 12, tzinfo=timezone.utc)

    def test_export_matches_pairs_and_keeps_only_process_fields(self):
        output = StringIO()
        csv_path = self.root / "activity.csv"
        with redirect_stdout(output):
            journal.add_event("вопрос_по_базе", "answer", "старый текст", "")
            journal.add_request("вопрос_по_базе", "answer", self.start, self.start + timedelta(seconds=1))
            journal.add_request("сбой_поставщика", "fallback", self.start, self.start + timedelta(seconds=3))
            export_activity(csv_path)
            generate_report()

        with csv_path.open(encoding="utf-8-sig", newline="") as output_file:
            reader = csv.DictReader(output_file)
            self.assertEqual(reader.fieldnames, ["case_id", "activity", "timestamp"])
            self.assertEqual(
                [(row["case_id"], row["activity"]) for row in reader],
                [("2", "received"), ("2", "answer"), ("4", "received"), ("4", "fallback")],
            )
        self.assertIn("received → fallback: 3.000000 с", output.getvalue())
        self.assertIn("Самый длительный переход по среднему времени: received → fallback", output.getvalue())
        self.assertIn("Записей без этапов пропущено: 1", output.getvalue())
        self.assertIn("Всего обращений: 3", output.getvalue())
        self.assertNotIn("старый текст", csv_path.read_text(encoding="utf-8-sig"))

    def test_failed_write_does_not_leave_half_a_request(self):
        journal.add_request("вопрос_по_базе", "answer", self.start, self.start)
        before = journal.journal_file.read_bytes()
        with patch.object(Path, "replace", side_effect=OSError):
            with self.assertRaises(OSError):
                journal.add_request("заявка", "transfer", self.start, self.start)
        self.assertEqual(journal.journal_file.read_bytes(), before)

    def test_export_cannot_overwrite_the_journal(self):
        journal.add_request("вопрос_по_базе", "answer", self.start, self.start)
        before = journal.journal_file.read_bytes()
        with self.assertRaises(FileExistsError):
            export_activity(journal.journal_file)
        self.assertEqual(journal.journal_file.read_bytes(), before)
