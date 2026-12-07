# main.py
from agent import UniHelperAgent
from journal import add_event
from report import generate_report


def main():
    print("=" * 50)
    print("Добро пожаловать в UniHelper!")
    print("Я помогаю первокурсникам МГТУ. Задайте свой вопрос.")
    print("Сводка по журналу: /report. Для выхода напишите 'выход'.")
    print("=" * 50)

    agent = UniHelperAgent()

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
        if command == '/report':
            try:
                generate_report()
            except (OSError, ValueError):
                print("UniHelper: Не удалось прочитать журнал.")
            continue

        response, category = agent.get_response(user_input)
        if category in {"жалоба", "заявка"}:
            action = "transfer"
        elif category == "вопрос_по_базе":
            action = "answer"
        else:
            action = "refuse"

        try:
            # Сохраняем только категорию и действие. Текст может содержать личные данные.
            add_event(category, action, "", "")
        except (OSError, ValueError):
            print("UniHelper: Не удалось записать обращение в журнал.")

        # Выводим ответ
        print(f"UniHelper: {response}")

        # Для отладки (потом уберем): показываем категорию
        print(f"[Система: Категория обращения - {category}]")


if __name__ == "__main__":
    main()
