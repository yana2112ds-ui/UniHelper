from datetime import datetime

from agent import ESCALATION_KEYWORDS, FALLBACK_CATEGORY, UniHelperAgent
from answer_provider import configured_provider
from delivery import SENT, notify_staff
from journal import add_delivery_status, add_request
from report import generate_report, show_queue


def main():
    print("=" * 50)
    print("Добро пожаловать в UniHelper!")
    print("Я помогаю первокурсникам МГТУ. Задайте свой вопрос.")
    print("Сводка: /report. Очередь: /queue. Для выхода напишите 'выход'.")
    print("=" * 50)

    agent = UniHelperAgent(answer_provider=configured_provider())

    while True:
        try:
            user_input = input("\nВы: ")
        except EOFError:
            print()
            break

        command = user_input.strip().casefold()
        if command == 'выход':
            print("UniHelper: До свидания! Удачи в учебе.")
            break
        if command in {'/report', '/queue'}:
            try:
                if command == '/queue':
                    show_queue()
                else:
                    generate_report()
            except (OSError, ValueError):
                print("UniHelper: Не удалось прочитать журнал.")
            continue

        received_at = datetime.now().astimezone()
        response, category = agent.get_response(user_input)
        completed_at = datetime.now().astimezone()
        if category in ESCALATION_KEYWORDS:
            action = "transfer"
        elif category == "вопрос_по_базе":
            action = "answer"
        elif category == FALLBACK_CATEGORY:
            action = "fallback"
        else:
            action = "refuse"

        try:
            # Сохраняем только категорию и действие. Текст может содержать личные данные.
            event = add_request(category, action, received_at, completed_at)
        except (OSError, ValueError):
            print("UniHelper: Не удалось записать обращение в журнал.")

        else:
            if action == "transfer":
                response += f" Номер обращения в локальной очереди: {event['id']}."
                delivery = notify_staff(event)
                if delivery is not None:
                    try:
                        add_delivery_status(event["id"], category, delivery)
                    except (OSError, ValueError):
                        print("UniHelper: Не удалось сохранить статус доставки.")
                    if delivery == SENT:
                        response += " Почтовый сервер принял уведомление."
                    else:
                        response += " Не удалось отправить уведомление. Заявка осталась в очереди."

        # Выводим ответ
        print(f"UniHelper: {response}")

        # Для отладки (потом уберем): показываем категорию
        print(f"[Система: Категория обращения - {category}]")


if __name__ == "__main__":
    main()
