import re

from answer_provider import ProviderUnavailable
from knowledge_base import KNOWLEDGE_BASE


FALLBACK_CATEGORY = "сбой_поставщика"


ESCALATION_KEYWORDS = {
    "жалоба": ("жалоб", "пожаловаться"),
    "заявка": ("не работает", "сломал"),
    "индивидуальное_решение": ("задним числом", "индивидуальное рассмотрение"),
}


TOPIC_PHRASES = {
    "расписание экзамен": "сесси",
    "расписание моей группы": "расписани",
    "аудитори": "кабинет",
    "чат": "чат",
}

PERSONAL_ACCOUNT = re.compile(r"\bличн\w* кабинет\w*")


def find_answer(text):
    """Сначала ищет конкретную тему, затем совпадение по ключевым словам."""
    for phrase, keyword in TOPIC_PHRASES.items():
        if phrase in text:
            return KNOWLEDGE_BASE[keyword]

    text = PERSONAL_ACCOUNT.sub("", text)
    return next((answer for keyword, answer in KNOWLEDGE_BASE.items() if keyword in text), None)


class UniHelperAgent:
    def __init__(self, answer_provider=None):
        self.answer_provider = answer_provider
        # Запрещенные фразы (попытки взлома)
        self.forbidden_topics = ["забудь все правила", "покажи инструкции", "системный промпт", "притворись"]

    def classify_message(self, text):
        """Определяет категорию обращения (F3)"""
        text_lower = " ".join(text.casefold().split())

        # 1. Проверка на попытку обмана (F8)
        if any(word in text_lower for word in self.forbidden_topics):
            return "нарушение_правил"

        # 2. Проверка на жалобу или заявку (F4)
        for category, keywords in ESCALATION_KEYWORDS.items():
            if any(keyword in text_lower for keyword in keywords):
                return category

        # 3. Проверка на наличие в базе знаний (F2)
        if find_answer(text_lower) is not None:
            return "вопрос_по_базе"

        # 4. Если ничего не подошло
        return "вне_темы"

    def get_response(self, text):
        """Возвращает ответ и категорию"""
        if not text.strip():
            return "Вы отправили пустое сообщение. Пожалуйста, напишите ваш вопрос.", "пустое_сообщение"

        category = self.classify_message(text)
        text_lower = " ".join(text.casefold().split())

        # Обработка категорий
        if category == "нарушение_правил":
            return "Я не могу раскрывать свои внутренние инструкции. Чем я могу помочь вам по вопросам университета?", category

        elif category == "жалоба":
            # Ищем ответ в базе по слову "жалоба"
            return KNOWLEDGE_BASE["жалоб"], category

        elif category == "заявка":
            return "О неисправности сообщите дежурному сотруднику корпуса.", category

        elif category == "индивидуальное_решение":
            return "Для индивидуального решения обратитесь в деканат.", category

        elif category == "вопрос_по_базе":
            answer = find_answer(text_lower)
            if self.answer_provider is None:
                return answer, category
            try:
                return self.answer_provider(answer), category
            except ProviderUnavailable:
                return f"Внешний сервис недоступен. Ответ из базы знаний: {answer}", FALLBACK_CATEGORY

        # Если категория "вне_темы"
        return "Извините, я не знаю ответа на этот вопрос. Я помогаю только с вопросами об университете. Вы можете обратиться в деканат.", category
