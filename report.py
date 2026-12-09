
from pathlib import Path
from collections import Counter

from journal import load_journal

BASE_DIR = Path(__file__).resolve().parent
JOURNAL_FILE = BASE_DIR / "journal.json"


def generate_report():
    if not JOURNAL_FILE.exists():
        print("Журнал не найден.")
        return

    journal = load_journal()

    total = len(journal)

    categories = Counter(
        event.get("category", "unknown")
        for event in journal
    )

    transferred = sum(
        1 for event in journal
        if event.get("action") == "transfer"
    )

    print("\n========== UNIHELPER REPORT ==========")
    print(f"\nВсего обращений: {total}")

    print("\nПо категориям:")
    for category, count in categories.items():
        print(f"{category}: {count}")

    print(f"\nТребуют рассмотрения сотрудником: {transferred}")
    print("\n======================================\n")


def show_queue():
    """Показывает зарегистрированные обращения для просмотра сотрудником."""
    print("Локальная очередь обращений:")
    queued = [event for event in load_journal() if event.get("action") == "transfer"]
    if not queued:
        print("Очередь пуста.")
        return

    for event in queued:
        print(f"№{event.get('id', '—')} | {event.get('category', '—')}")


if __name__ == "__main__":
    generate_report()
