import unittest

from agent import UniHelperAgent
from knowledge_base import KNOWLEDGE_BASE


class SurveyQuestionTests(unittest.TestCase):
    def test_selects_specific_answers_for_overlapping_keywords(self):
        agent = UniHelperAgent()
        for question, key in (
            ("Где посмотреть расписание моей группы?", "расписани"),
            ("Как узнать, в какой аудитории пара?", "кабинет"),
            ("Когда публикуют расписание экзаменов?", "сесси"),
            ("Где найти чат моей группы?", "чат"),
        ):
            with self.subTest(question=question):
                self.assertEqual(agent.get_response(question), (KNOWLEDGE_BASE[key], "вопрос_по_базе"))

    def test_personal_account_is_not_confused_with_a_classroom(self):
        question = "Куда обратиться, если не получается войти в личный кабинет?"
        self.assertEqual(UniHelperAgent().get_response(question)[1], "вне_темы")
