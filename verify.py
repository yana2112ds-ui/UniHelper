
from journal import (
    load_journal,
    calculate_hash,
    GENESIS_HASH
)


def verify_journal():
    """Проверяет целостность SHA-256 хэш-цепочки."""

    journal = load_journal()

    if not journal:
        print("Журнал пуст.")
        return True

    previous_hash = GENESIS_HASH

    for index, event in enumerate(journal):

        # Проверяем наличие обязательных полей
        if "hash" not in event or "previous_hash" not in event:
            print(f"ОШИБКА: запись №{index + 1} не содержит хэшей.")
            return False

        # Проверяем связь с предыдущей записью
        if event["previous_hash"] != previous_hash:
            print(
                f"ОШИБКА: нарушена связь в записи №{index + 1}."
            )
            return False

        # Пересчитываем хэш текущей записи
        calculated_hash = calculate_hash(event)

        # Сравниваем с сохранённым хэшем
        if calculated_hash != event["hash"]:
            print(
                f"ОШИБКА: запись №{index + 1} была изменена!"
            )
            return False

        previous_hash = event["hash"]

    print("ПРОВЕРКА ПРОЙДЕНА!")
    print("Хэш-цепочка не нарушена.")
    print(f"Проверено записей: {len(journal)}")

    return True


if __name__ == "__main__":
    verify_journal()

