
import json
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent
JOURNAL_FILE = BASE_DIR / "journal.json"


def generate_report():
    if not JOURNAL_FILE.exists():
        print("Журнал не найден.")
        return

    with open(JOURNAL_FILE, "r", encoding="utf-8") as file:
        journal = json.load(file)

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


if __name__ == "__main__":
    generate_report()
