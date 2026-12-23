"""
ШАГ 5 (v2): Просмотрщик статистики с разбивкой по дням.

Показывает:
1. Общее время за всё время
2. Время по каждому ДНЮ (от самого свежего к самому старому),
   и внутри дня - по каким программам ушло время
3. Топ заголовков внутри каждой программы (за всё время)

Дата берётся из start_time, который и так уже сохраняется в базе -
там формат "ГГГГ-ММ-ДД ЧЧ:ММ:СС", поэтому дату можно просто "отрезать"
как первые 10 символов строки.
"""

import sqlite3
from collections import defaultdict


DB_NAME = "sessions.db"


def format_duration(total_seconds):
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60

    parts = []
    if hours > 0:
        parts.append(f"{hours}ч")
    if minutes > 0:
        parts.append(f"{minutes}м")
    if seconds > 0 or not parts:
        parts.append(f"{seconds}с")
    return " ".join(parts)


def main():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("SELECT process_name, window_title, start_time, duration_seconds FROM sessions")
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        print("В базе пока нет данных. Запусти сначала combined_tracker.py.")
        return

    total_by_process = defaultdict(int)
    total_by_title = defaultdict(lambda: defaultdict(int))

    # Новое: время по дням, и внутри дня - по программам
    # total_by_day["2026-07-24"]["Google Chrome"] = 300 (секунд)
    total_by_day = defaultdict(lambda: defaultdict(int))

    grand_total = 0

    for process_name, window_title, start_time, duration in rows:
        # start_time выглядит как "2026-07-24 14:05:12"
        # Первые 10 символов - это как раз дата "2026-07-24"
        day = start_time[:10]

        total_by_process[process_name] += duration
        total_by_title[process_name][window_title] += duration
        total_by_day[day][process_name] += duration
        grand_total += duration

    print("=" * 50)
    print(f"ОБЩЕЕ ВРЕМЯ АКТИВНОЙ УЧЁБЫ (ЗА ВСЁ ВРЕМЯ): {format_duration(grand_total)}")
    print("=" * 50)

    # --- Разбивка по дням, от самого свежего дня к самому старому ---
    print("\n--- ПО ДНЯМ ---")
    sorted_days = sorted(total_by_day.keys(), reverse=True)

    for day in sorted_days:
        day_processes = total_by_day[day]
        day_total = sum(day_processes.values())
        print(f"\n{day} — всего {format_duration(day_total)}")

        sorted_day_processes = sorted(day_processes.items(), key=lambda item: item[1], reverse=True)
        for process_name, duration in sorted_day_processes:
            print(f"   {format_duration(duration):>10}  {process_name}")

    # --- Разбивка по программам за всё время, с деталями заголовков ---
    print("\n" + "=" * 50)
    print("--- ПО ПРОГРАММАМ (ЗА ВСЁ ВРЕМЯ, С ДЕТАЛЯМИ) ---")
    sorted_processes = sorted(total_by_process.items(), key=lambda item: item[1], reverse=True)

    for process_name, process_total in sorted_processes:
        print(f"\n{process_name}: {format_duration(process_total)}")
        titles = total_by_title[process_name]
        sorted_titles = sorted(titles.items(), key=lambda item: item[1], reverse=True)
        for title, duration in sorted_titles[:5]:
            title_display = title if title else "(без названия)"
            print(f"   {format_duration(duration):>10}  {title_display}")


if __name__ == "__main__":
    main()