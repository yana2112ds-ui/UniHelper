
import json
import hashlib
from pathlib import Path
from datetime import datetime

# Путь к файлу журнала
BASE_DIR = Path(__file__).resolve().parent
journal_file = BASE_DIR / "journal.json"

# Начальный хэш цепочки
GENESIS_HASH = "0" * 64


def calculate_hash(event):
    """Вычисляет SHA-256 хэш записи."""

    # Исключаем собственный hash из вычисляемых данных
    data = {
        key: value
        for key, value in event.items()
        if key != "hash"
    }

    # Преобразуем запись в стабильную JSON-строку
    json_data = json.dumps(
        data,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":")
    )

    # Вычисляем SHA-256
    return hashlib.sha256(
        json_data.encode("utf-8")
    ).hexdigest()


def load_journal():
    """Загружает журнал из JSON."""

    if not journal_file.exists():
        return []

    with open(journal_file, "r", encoding="utf-8") as file:
        journal = json.load(file)

    if not isinstance(journal, list):
        raise ValueError("Журнал должен содержать JSON-список")

    return journal


def save_journal(journal):
    """Сохраняет журнал в JSON."""

    with open(journal_file, "w", encoding="utf-8") as file:
        json.dump(
            journal,
            file,
            ensure_ascii=False,
            indent=4
        )


def rebuild_chain(journal):
    """Создаёт хэш-цепочку для существующих записей."""

    previous_hash = GENESIS_HASH

    for event in journal:
        event.pop("hash", None)

        event["previous_hash"] = previous_hash

        current_hash = calculate_hash(event)
        event["hash"] = current_hash

        previous_hash = current_hash

    return journal


def add_event(category, action, message, response):
    """Добавляет событие в журнал с SHA-256."""

    journal = load_journal()

    # Если в старых записях ещё нет хэшей,
    # создаём цепочку для всего существующего журнала
    if any(
        "hash" not in event or "previous_hash" not in event
        for event in journal
    ):
        rebuild_chain(journal)

    previous_hash = (
        journal[-1]["hash"]
        if journal
        else GENESIS_HASH
    )

    event = {
        "id": len(journal) + 1,
        "timestamp": datetime.now().astimezone().isoformat(),
        "category": category,
        "action": action,
        "message": message,
        "response": response,
        "previous_hash": previous_hash
    }

    event["hash"] = calculate_hash(event)

    journal.append(event)
    save_journal(journal)

    print("Событие успешно записано в журнал!")
    return event
