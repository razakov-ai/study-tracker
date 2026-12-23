"""
ШАГ 7: Веб-дашборд с классификацией по ПРЕДМЕТАМ.

Раньше мы группировали время только по программе (Google Chrome,
VS Code) - но "5 часов в Chrome" ничего не говорит, SAT это был или
YouTube. Теперь дополнительно классифицируем каждую сессию по
ПРЕДМЕТУ, глядя на ключевые слова в заголовке окна.

ВАЖНО: словарь SUBJECT_KEYWORDS ниже - это то, что тебе стоит
донастроить под себя. Смотри в sessions.db (или в старых выводах
view_stats.py), какие у тебя реальные заголовки окон, и добавляй
новые строчки в словарь.
"""

import sqlite3
from collections import defaultdict
from flask import Flask, render_template, jsonify

app = Flask(__name__)
DB_NAME = "sessions.db"


# Словарь: "Название предмета" -> список ключевых слов, которые ищем
# в заголовке окна (без учёта регистра). Если найдено любое слово из
# списка - сессия относится к этому предмету.
#
# ПОРЯДОК ВАЖЕН: словарь проверяется сверху вниз, и берётся ПЕРВОЕ
# совпадение. Поэтому более конкретные категории (например "SAT")
# нужно писать выше более общих (например "LMS").
SUBJECT_KEYWORDS = {
    "SAT Prep":            ["sat"],
    "Учёба (LMS)":          ["lms", "master education"],
    "Математика (Desmos)":  ["desmos"],
    "Программирование":     [".py", "visual studio code", "github", "study_tracker"],
    "Соцсети/Мессенджеры":  ["whatsapp", "instagram", "telegram", "tiktok"],
}


def classify_subject(window_title, process_name):
    """
    Определяет предмет по заголовку окна. Если ни одно ключевое слово
    не подошло - используем имя программы как запасной вариант
    (например 'Проводник Windows' так и останется как есть).
    """
    title_lower = (window_title or "").lower()

    for subject, keywords in SUBJECT_KEYWORDS.items():
        for keyword in keywords:
            if keyword in title_lower:
                return subject

    return process_name  # запасной вариант - не нашли совпадения


def get_stats():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT process_name, window_title, start_time, duration_seconds FROM sessions")
    rows = cursor.fetchall()
    conn.close()

    by_day_subject = defaultdict(lambda: defaultdict(int))  # день -> предмет -> секунды
    by_subject = defaultdict(int)                            # предмет -> секунды (за всё время)
    by_process = defaultdict(int)                             # программа -> секунды (как раньше)
    total_seconds = 0

    for process_name, window_title, start_time, duration in rows:
        day = start_time[:10]
        subject = classify_subject(window_title, process_name)

        by_day_subject[day][subject] += duration
        by_subject[subject] += duration
        by_process[process_name] += duration
        total_seconds += duration

    by_day_subject_normal = {day: dict(subjects) for day, subjects in by_day_subject.items()}

    return {
        "total_seconds": total_seconds,
        "by_day_subject": by_day_subject_normal,
        "by_subject": dict(by_subject),
        "by_process": dict(by_process),
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/stats")
def api_stats():
    return jsonify(get_stats())


if __name__ == "__main__":
    # host="0.0.0.0" значит "принимай подключения с любого устройства
    # в этой же сети Wi-Fi", а не только с самого ноутбука.
    # Без этого телефон не смог бы достучаться до сервера.
    app.run(host="0.0.0.0", port=5000, debug=True)