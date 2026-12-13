import os
import smtplib
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import journal
from delivery import FAILED, SENT, notify_staff
from main import main


class DeliveryTests(unittest.TestCase):
    settings = {
        "UNIHELPER_SMTP_TO": "staff@example.invalid",
        "UNIHELPER_SMTP_FROM": "unihelper@example.invalid",
        "UNIHELPER_SMTP_HOST": "smtp.example.invalid",
    }
    event = {"id": 2, "category": "заявка", "timestamp": "2026-12-14T12:00:00+03:00"}

    def test_smtp_is_opt_in(self):
        with patch.dict(os.environ, {}, clear=True), patch("delivery.smtplib.SMTP") as smtp:
            self.assertIsNone(notify_staff(self.event))
        smtp.assert_not_called()

    def test_smtp_negotiates_tls_and_sends_only_request_metadata(self):
        event = {**self.event, "message": "личный маркер", "response": "маркер ответа"}
        with patch.dict(os.environ, self.settings, clear=True), patch("delivery.smtplib.SMTP") as smtp:
            self.assertEqual(notify_staff(event), SENT)
        connection = smtp.return_value.__enter__.return_value
        self.assertEqual([call[0] for call in connection.method_calls], ["starttls", "send_message"])
        message = connection.send_message.call_args.args[0]
        self.assertIn("Номер: 2", message.get_content())
        self.assertIn("Категория: заявка", message.get_content())
        self.assertNotIn("маркер", message.get_content())

    def test_failure_retains_queue_and_does_not_inflate_report(self):
        with tempfile.TemporaryDirectory() as folder:
            log_path = Path(folder) / "journal.json"
            output = StringIO()
            messages = ["Лифт не работает. Личный маркер", "/queue", "/report", "выход"]
            with (
                patch.object(journal, "journal_file", log_path),
                patch.dict(os.environ, self.settings, clear=True),
                patch("delivery.smtplib.SMTP", side_effect=smtplib.SMTPConnectError(421, "offline")),
                patch("builtins.input", side_effect=messages),
                redirect_stdout(output),
            ):
                main()
            events = journal.load_journal(log_path)
            journal.validate_chain(events)
            self.assertEqual([event["action"] for event in events], ["received", "transfer", FAILED])
            self.assertEqual(events[-1]["request_id"], events[1]["id"])
            self.assertIn("№2 | заявка | ошибка доставки", output.getvalue())
            self.assertIn("Всего обращений: 1", output.getvalue())
            self.assertNotIn("Личный маркер", log_path.read_text(encoding="utf-8"))
