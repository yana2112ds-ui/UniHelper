# main.py
from agent import UniHelperAgent


def main():
    print("=" * 50)
    print("Добро пожаловать в UniHelper!")
    print("Я помогаю первокурсникам МГТУ. Задайте свой вопрос.")
    print("Для выхода напишите 'выход'.")
    print("=" * 50)

    agent = UniHelperAgent()

    while True:
        user_input = input("\nВы: ")

        if user_input.lower() == 'выход':
            print("UniHelper: До свидания! Удачи в учебе.")
            break

        # Получаем ответ и категорию
        response, category = agent.get_response(user_input)

        # Выводим ответ
        print(f"UniHelper: {response}")

        # Для отладки (потом уберем): показываем категорию
        print(f"[Система: Категория обращения - {category}]")


if __name__ == "__main__":
    main()