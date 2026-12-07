# main.py
from agent import UniHelperAgent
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
            generate_report()
            continue

        # Получаем ответ и категорию
        response, category = agent.get_response(user_input)

        # Выводим ответ
        print(f"UniHelper: {response}")

        # Для отладки (потом уберем): показываем категорию
        print(f"[Система: Категория обращения - {category}]")


if __name__ == "__main__":
    main()
