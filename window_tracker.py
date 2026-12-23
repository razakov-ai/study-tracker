"""
ШАГ 2: Теперь мы не просто печатаем название окна, а:
1) Засекаем, сколько секунд каждое окно было активно
2) Сохраняем это в базу данных SQLite (файл sessions.db)

sqlite3 - встроена в Python, ставить отдельно не нужно.
"""

import time
import sqlite3
import win32gui
from datetime import datetime


DB_NAME = "sessions.db"


def init_database():
    """
    Эта функция запускается один раз при старте программы.
    Она создаёт файл базы данных (если его ещё нет) и таблицу внутри неё.

    connect() - открывает (или создаёт, если нет) файл базы.
    cursor() - это "указатель", через который мы отправляем SQL-команды.
    execute() - выполняет SQL-команду.
    CREATE TABLE IF NOT EXISTS - создать таблицу, только если её ещё нет
    (чтобы при повторном запуске программа не ругалась, что таблица уже есть).
    """
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            window_title TEXT,
            start_time TEXT,
            end_time TEXT,
            duration_seconds INTEGER
        )
    """)
    # id - уникальный номер строки, растёт сам (AUTOINCREMENT)
    # window_title - название окна (текст)
    # start_time / end_time - когда началось/закончилось (текст в формате даты)
    # duration_seconds - сколько секунд длилась сессия (целое число)

    conn.commit()  # commit() = "сохранить изменения на диск"
    conn.close()   # закрываем соединение, когда закончили


def save_session(window_title, start_time, end_time, duration_seconds):
    """
    Сохраняет одну законченную сессию в базу.
    Вызывается каждый раз, когда активное окно меняется.
    """
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO sessions (window_title, start_time, end_time, duration_seconds)
        VALUES (?, ?, ?, ?)
    """, (window_title, start_time, end_time, duration_seconds))
    # Знаки ? - это "заглушки" для значений. Python сам подставит туда
    # window_title, start_time и т.д. Так делают специально, чтобы избежать
    # ошибок и уязвимостей, если в названии окна вдруг окажутся спецсимволы.

    conn.commit()
    conn.close()


def get_active_window_title():
    window = win32gui.GetForegroundWindow()
    title = win32gui.GetWindowText(window)
    return title


def main():
    init_database()
    print(f"Трекер запущен. Данные сохраняются в {DB_NAME}")
    print("Останови нажатием Ctrl+C\n")

    current_title = get_active_window_title()
    session_start = datetime.now()

    try:
        while True:
            time.sleep(1)
            new_title = get_active_window_title()

            if new_title != current_title:
                # Окно сменилось -> закрываем предыдущую сессию
                session_end = datetime.now()
                duration = (session_end - session_start).total_seconds()

                # Записываем в базу, только если сессия длилась хотя бы 1 секунду
                # (игнорируем совсем короткие "мелькания" окон)
                if duration >= 1:
                    save_session(
                        window_title=current_title,
                        start_time=session_start.strftime("%Y-%m-%d %H:%M:%S"),
                        end_time=session_end.strftime("%Y-%m-%d %H:%M:%S"),
                        duration_seconds=int(duration)
                    )
                    print(f"Сохранено: '{current_title}' — {int(duration)} сек")

                # Начинаем считать новую сессию
                current_title = new_title
                session_start = datetime.now()

    except KeyboardInterrupt:
        # Когда нажали Ctrl+C - сохраняем последнюю незакрытую сессию,
        # чтобы не терять данные о последнем окне
        session_end = datetime.now()
        duration = (session_end - session_start).total_seconds()
        if duration >= 1:
            save_session(
                window_title=current_title,
                start_time=session_start.strftime("%Y-%m-%d %H:%M:%S"),
                end_time=session_end.strftime("%Y-%m-%d %H:%M:%S"),
                duration_seconds=int(duration)
            )
        print("\nТрекер остановлен. Данные сохранены.")


if __name__ == "__main__":
    main()