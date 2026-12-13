import hashlib
import json
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

BASE_DIR = Path(__file__).resolve().parent
journal_file = BASE_DIR / "journal.json"
GENESIS_HASH = "0" * 64
CHAIN_FIELDS = {"prev_hash", "previous_hash", "hash"}


def calculate_hash(event):
    """Вычисляет SHA-256 записи без поля hash."""
    data = {key: value for key, value in event.items() if key != "hash"}
    encoded = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def load_journal(path=None):
    """Загружает список записей из JSON."""
    path = journal_file if path is None else Path(path)
    try:
        with path.open(encoding="utf-8") as file:
            events = json.load(file)
    except FileNotFoundError:
        return []

    if not isinstance(events, list) or not all(isinstance(event, dict) for event in events):
        raise ValueError("Журнал должен содержать JSON-список объектов.")
    return events


def save_journal(events, path=None):
    """Записывает файл целиком с атомарной заменой."""
    path = journal_file if path is None else Path(path)
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as file:
        temporary_path = Path(file.name)
        try:
            json.dump(events, file, ensure_ascii=False, indent=4)
            file.write("\n")
            file.close()
            temporary_path.replace(path)
        finally:
            temporary_path.unlink(missing_ok=True)


def validate_chain(events):
    """Проверяет связи и хэши, возвращает последний хэш или сообщает об ошибке."""
    previous_hash = GENESIS_HASH
    for index, event in enumerate(events, start=1):
        links = {"prev_hash", "previous_hash"} & event.keys()
        if len(links) != 1 or "hash" not in event:
            raise ValueError(f"Запись №{index} содержит неполные или неоднозначные поля хэша.")
        link = next(iter(links))
        if event[link] != previous_hash:
            raise ValueError(f"Нарушена связь в записи №{index}.")
        if calculate_hash(event) != event["hash"]:
            raise ValueError(f"Запись №{index} была изменена.")
        previous_hash = event["hash"]
    return previous_hash


def migrate_legacy_journal(path):
    """Добавляет хэши только в явно выбранный полностью неподписанный журнал."""
    events = load_journal(path)
    if not events:
        raise ValueError("Для переноса нужен непустой старый журнал.")
    if any(CHAIN_FIELDS & event.keys() for event in events):
        raise ValueError("Перенос разрешён только для журнала, где никогда не было хэшей.")

    previous_hash = GENESIS_HASH
    for event in events:
        event["prev_hash"] = previous_hash
        event["hash"] = calculate_hash(event)
        previous_hash = event["hash"]
    save_journal(events, path)
    return len(events)


def _append_event(events, previous_hash, timestamp, category, action, message="", response="", **metadata):
    event = {
        "id": len(events) + 1,
        "timestamp": timestamp.isoformat(),
        "category": category,
        "action": action,
        "message": message,
        "response": response,
        "prev_hash": previous_hash,
        **metadata,
    }
    event["hash"] = calculate_hash(event)
    events.append(event)
    return event


def add_event(category, action, message, response):
    """Добавляет одиночное событие в прежнем формате."""
    events = load_journal()
    previous_hash = validate_chain(events)
    event = _append_event(
        events, previous_hash, datetime.now().astimezone(), category, action, message, response
    )
    save_journal(events)
    print("Событие успешно записано в журнал!")
    return event


def add_request(category, action, received_at, completed_at):
    """Сохраняет приём и результат обращения одной атомарной записью файла."""
    events = load_journal()
    previous_hash = validate_chain(events)
    case_id = len(events) + 1
    received = _append_event(
        events, previous_hash, received_at, category, "received",
        case_id=case_id, activity="received",
    )
    completed = _append_event(
        events, received["hash"], completed_at, category, action,
        case_id=case_id, activity=action,
    )
    save_journal(events)
    return completed


def add_delivery_status(request_id, category, action):
    """Связывает попытку доставки с номером зарегистрированной заявки."""
    events = load_journal()
    previous_hash = validate_chain(events)
    _append_event(
        events, previous_hash, datetime.now().astimezone(), category, action,
        request_id=request_id,
    )
    save_journal(events)
