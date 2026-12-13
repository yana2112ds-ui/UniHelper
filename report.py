
import argparse
import csv
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean

import journal
from delivery import DELIVERY_ACTIONS, SENT


def generate_report():
    if not journal.journal_file.exists():
        print("Журнал не найден.")
        return

    events = [event for event in journal.load_journal() if event.get("action") not in DELIVERY_ACTIONS | {"received"}]

    total = len(events)

    categories = Counter(
        event.get("category", "unknown")
        for event in events
    )

    transferred = sum(
        1 for event in events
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
    events = journal.load_journal()
    queued = [event for event in events if event.get("action") == "transfer"]
    deliveries = {
        event.get("request_id"): event["action"]
        for event in events if event.get("action") in DELIVERY_ACTIONS
    }
    if not queued:
        print("Очередь пуста.")
        return

    for event in queued:
        request_id = event.get("id", "—")
        status = deliveries.get(request_id)
        line = f"№{request_id} | {event.get('category', '—')}"
        if status is not None:
            line += " | принято почтой" if status == SENT else " | ошибка доставки"
        print(line)


def export_activity(destination):
    """Выгружает этапы и сравнивает среднее время переходов."""
    events = journal.load_journal()
    journal.validate_chain(events)
    fields = ("case_id", "activity", "timestamp")
    rows = [
        {field: event[field] for field in fields}
        for event in events if all(field in event for field in fields)
    ]
    durations = defaultdict(list)
    preceding = {}
    for row in rows:
        case_id = row["case_id"]
        activity = row["activity"]
        timestamp = datetime.fromisoformat(row["timestamp"])
        if activity == "received":
            preceding[case_id] = timestamp
        elif case_id in preceding:
            seconds = (timestamp - preceding.pop(case_id)).total_seconds()
            if seconds >= 0:
                durations[("received", activity)].append(seconds)

    with destination.open("x", encoding="utf-8-sig", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Выгружено событий: {len(rows)}. Записей без этапов пропущено: {len(events) - len(rows)}.")
    if not durations:
        print("Недостаточно данных для сравнения переходов.")
        return
    summary = sorted(
        ((source, target, mean(samples), len(samples)) for (source, target), samples in durations.items()),
        key=lambda item: (-item[2], item[1]),
    )
    for source, target, average, count in summary:
        print(f"{source} → {target}: {average:.6f} с в среднем (n={count})")
    source, target, _, _ = summary[0]
    print(f"Самый длительный переход по среднему времени: {source} → {target}.")


def main():
    parser = argparse.ArgumentParser(description="Сводка и экспорт UniHelper")
    parser.add_argument("--csv", type=Path, help="Сохранить этапы в новый CSV-файл")
    args = parser.parse_args()
    try:
        if args.csv is None:
            generate_report()
        else:
            export_activity(args.csv)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Ошибка: {error}\n")


if __name__ == "__main__":
    main()
