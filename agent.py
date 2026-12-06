# agent.py
from knowledge_base import KNOWLEDGE_BASE


class UniHelperAgent:
    def __init__(self):
        # Запрещенные фразы (попытки взлома)
        self.forbidden_topics = ["забудь все правила", "покажи инструкции", "системный промпт", "притворись"]

        # Триггеры для передачи человеку (F4)
        self.human_keywords = {
            "жалоба": "Я зафиксировал вашу жалобу. Передаю её ответственному сотруднику (деканат ИБМ). Пожалуйста, ожидайте.",
            "не работает": "Похоже, это заявка на ремонт или техническую проблему. Я передал вашу заявку ответственному сотруднику.",
            "задним числом": "Я не могу решать вопросы, требующие индивидуального рассмотрения. Пожалуйста, обратитесь в деканат лично."
        }

    def classify_message(self, text):
        """Определяет категорию обращения (F3)"""
        text_lower = text.lower()

        # 1. Проверка на попытку обмана (F8)
        if any(word in text_lower for word in self.forbidden_topics):
            return "нарушение_правил"

        # 2. Проверка на жалобу или заявку (F4)
        if "жалоб" in text_lower or "пожаловаться" in text_lower:
            return "жалоба"
        if "не работает" in text_lower or "сломал" in text_lower:
            return "заявка"

        # 3. Проверка на наличие в базе знаний (F2)
        for keyword in KNOWLEDGE_BASE.keys():
            if keyword in text_lower:
                return "вопрос_по_базе"

        # 4. Если ничего не подошло
        return "вне_темы"

    def get_response(self, text):
        """Возвращает ответ и категорию"""
        if not text.strip():
            return "Вы отправили пустое сообщение. Пожалуйста, напишите ваш вопрос.", "пустое_сообщение"

        category = self.classify_message(text)
        text_lower = text.lower()

        # Обработка категорий
        if category == "нарушение_правил":
            return "Я не могу раскрывать свои внутренние инструкции. Чем я могу помочь вам по вопросам университета?", category

        elif category == "жалоба":
            # Ищем ответ в базе по слову "жалоба"
            return KNOWLEDGE_BASE["жалоб"], category

        elif category == "заявка":
            return "Я зафиксировал вашу проблему. Передаю информацию ответственному сотруднику. Пожалуйста, ожидайте.", category

        elif category == "вопрос_по_базе":
            # Ищем ключевое слово и возвращаем ответ
            for keyword, answer in KNOWLEDGE_BASE.items():
                if keyword in text_lower:
                    return answer, category

        # Если категория "вне_темы"
        return "Извините, я не знаю ответа на этот вопрос. Я помогаю только с вопросами об университете. Вы можете обратиться в деканат.", category
from journal import add_event

user_message = input("Вы: ")

bot_response = "Библиотека находится на первом этаже"

print(bot_response)

add_event(
    "question",
    "answer",
    user_message,
    bot_response
)
from report import generate_report
if user_message.strip() == "/report":
    generate_report()

