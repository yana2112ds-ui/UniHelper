import argparse
from pathlib import Path

from journal import load_journal, migrate_legacy_journal, validate_chain


def verify_journal(path=None):
    """Проверяет целостность SHA-256 хэш-цепочки."""
    try:
        if path is not None and not Path(path).is_file():
            raise ValueError("Файл журнала не найден.")
        events = load_journal(path)
        validate_chain(events)
    except (OSError, ValueError) as error:
        print(f"ОШИБКА: {error}")
        return False

    if not events:
        print("Журнал пуст.")
        return True

    print("ПРОВЕРКА ПРОЙДЕНА!")
    print("Хэш-цепочка не нарушена.")
    print(f"Проверено записей: {len(events)}")
    return True


def main():
    parser = argparse.ArgumentParser(description="Проверка хэш-цепочки UniHelper")
    parser.add_argument("path", type=Path, nargs="?", help="Путь к журналу или его копии")
    parser.add_argument("--migrate-legacy", action="store_true", help="Добавить хэши в старый журнал")
    args = parser.parse_args()
    if args.migrate_legacy:
        if args.path is None:
            parser.error("--migrate-legacy требует явного пути к файлу")
        try:
            count = migrate_legacy_journal(args.path)
        except (OSError, ValueError) as error:
            print(f"ОШИБКА: {error}")
            return 1
        print(f"Добавлены хэши к записям: {count}")
    return 0 if verify_journal(args.path) else 1


if __name__ == "__main__":
    raise SystemExit(main())
