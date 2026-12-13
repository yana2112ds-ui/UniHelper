import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

import journal
from agent import FALLBACK_CATEGORY, UniHelperAgent
from answer_provider import TIMEOUT_SECONDS, HttpAnswerProvider
from knowledge_base import KNOWLEDGE_BASE
from main import main


class AnswerProviderTests(unittest.TestCase):
    url = "https://provider.example.invalid/answer"
    question = "Где библиотека? МАРКЕР_ВВОДА"
    known_answer = KNOWLEDGE_BASE["библиотек"]

    def test_provider_receives_only_reference_answer(self):
        with patch("answer_provider.urlopen", return_value=io.BytesIO(b'{"answer":"ok"}')) as call:
            response = UniHelperAgent(HttpAnswerProvider(self.url)).get_response(self.question)
        self.assertEqual(response, ("ok", "вопрос_по_базе"))
        request = call.call_args.args[0]
        self.assertEqual(json.loads(request.data), {"reference_answer": self.known_answer})
        self.assertEqual(call.call_args.kwargs["timeout"], TIMEOUT_SECONDS)

    def test_timeouts_and_connection_failures_use_local_answer(self):
        agent = UniHelperAgent(HttpAnswerProvider(self.url))
        for error in (TimeoutError(), URLError("соединение недоступно")):
            with self.subTest(error=type(error)), patch("answer_provider.urlopen", side_effect=error):
                answer, category = agent.get_response(self.question)
            self.assertEqual(category, FALLBACK_CATEGORY)
            self.assertIn(self.known_answer, answer)

    def test_bad_provider_response_is_logged_and_console_continues(self):
        with tempfile.TemporaryDirectory() as folder:
            log_path = Path(folder) / "journal.json"
            output = io.StringIO()
            with (
                patch.object(journal, "journal_file", log_path),
                patch.dict("os.environ", {"UNIHELPER_PROVIDER_URL": self.url}),
                patch("answer_provider.urlopen", return_value=io.BytesIO(b'{"answer":null}')),
                patch("builtins.input", side_effect=[self.question, "выход"]),
                redirect_stdout(output),
            ):
                main()
            entry = journal.load_journal(log_path)[-1]
            self.assertEqual((entry["category"], entry["action"]), (FALLBACK_CATEGORY, "fallback"))
            self.assertEqual((entry["message"], entry["response"]), ("", ""))
            self.assertIn(self.known_answer, output.getvalue())
            self.assertIn("До свидания", output.getvalue())

    def test_escalations_and_out_of_scope_requests_stay_local(self):
        with patch("answer_provider.urlopen") as call:
            agent = UniHelperAgent(HttpAnswerProvider(self.url))
            self.assertEqual(agent.get_response("Не работает лифт")[1], "заявка")
            self.assertEqual(agent.get_response("Как сварить борщ?")[1], "вне_темы")
        call.assert_not_called()


class OllamaTests(unittest.TestCase):
    def test_ollama_uses_native_payload_and_a_local_default_url(self):
        from answer_provider import OLLAMA_TIMEOUT_SECONDS, OLLAMA_URL, configured_provider

        with (
            patch.dict("os.environ", {"UNIHELPER_OLLAMA_MODEL": "qwen2.5:0.5b"}, clear=True),
            patch("answer_provider.urlopen", return_value=io.BytesIO(b'{"response":"ok","done":true}')) as call,
        ):
            self.assertEqual(configured_provider()("Справка из базы"), "ok")
        request = call.call_args.args[0]
        self.assertEqual(request.full_url, OLLAMA_URL)
        payload = json.loads(request.data)
        self.assertEqual(payload["model"], "qwen2.5:0.5b")
        self.assertEqual(payload["prompt"], "Справка из базы")
        self.assertIs(payload["stream"], False)
        self.assertEqual(call.call_args.kwargs["timeout"], OLLAMA_TIMEOUT_SECONDS)

    def test_ollama_connection_error_uses_local_answer(self):
        from answer_provider import configured_provider

        with (
            patch.dict("os.environ", {"UNIHELPER_OLLAMA_MODEL": "qwen2.5:0.5b"}, clear=True),
            patch("answer_provider.urlopen", side_effect=URLError("offline")),
        ):
            answer, category = UniHelperAgent(configured_provider()).get_response("Где библиотека?")
        self.assertEqual(category, FALLBACK_CATEGORY)
        self.assertIn(KNOWLEDGE_BASE["библиотек"], answer)
