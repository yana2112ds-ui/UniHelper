import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import journal
from agent import UniHelperAgent
from main import main


class EscalationTests(unittest.TestCase):
    def test_three_routes_take_priority_over_knowledge_base(self):
        agent = UniHelperAgent()
        for question, expected in (
            ("Куда подать жалобу на условия в аудитории?", "жалоба"),
            ("В корпусе не\tработает лифт", "заявка"),
            ("Кто может оформить справку задним числом?", "индивидуальное_решение"),
        ):
            with self.subTest(question=question):
                self.assertEqual(agent.get_response(question)[1], expected)

    def test_queue_contains_only_escalations_and_no_message_text(self):
        with tempfile.TemporaryDirectory() as folder:
            journal_path = Path(folder) / "journal.json"
            output = io.StringIO()
            messages = [
                "Где библиотека?",
                "Нужна справка задним числом. ЛИЧНЫЙ_МАРКЕР",
                "/queue",
                "выход",
            ]
            with patch.object(journal, "journal_file", journal_path), \
                 patch("builtins.input", side_effect=messages), redirect_stdout(output):
                main()
            self.assertIn("Номер обращения в локальной очереди: 4", output.getvalue())
            self.assertIn("№4 | индивидуальное_решение", output.getvalue())
            self.assertNotIn("№1 |", output.getvalue())
            self.assertNotIn("ЛИЧНЫЙ_МАРКЕР", journal_path.read_text(encoding="utf-8"))

    def test_failed_write_does_not_confirm_queue_registration(self):
        output = io.StringIO()
        with patch("main.add_request", side_effect=OSError), \
             patch("builtins.input", side_effect=["Лифт не работает", "выход"]), \
             redirect_stdout(output):
            main()
        self.assertIn("Не удалось записать", output.getvalue())
        self.assertNotIn("Номер обращения", output.getvalue())
