"""
ШАГ 4 (v3): Трекер с защитой от сна/зависания компьютера.

Новое по сравнению с прошлой версией:
1. Обнаружение "провалов во времени" (комп заснул, завис, или Windows
   поставила процесс на паузу) - если между проверками реально прошло
   намного больше секунды, эта пауза НЕ засчитывается в активное время.
2. Защита от ошибок камеры во время работы (не только при старте) -
   если камера вдруг перестала отвечать, скрипт не падает, а просто
   считает, что лица не видно.
"""

import cv2
import time
import sqlite3
import win32gui
import win32process
import psutil
from datetime import datetime


DB_NAME = "sessions.db"
CASCADE_FILE = "haarcascade_frontalface_default.xml"

# Если между двумя проверками реально прошло больше этого числа секунд -
# считаем, что был провал (сон, зависание), а не обычная секунда работы
GAP_THRESHOLD_SECONDS = 5

FRIENDLY_NAMES = {
    "chrome.exe": "Google Chrome",
    "Code.exe": "VS Code",
    "WhatsApp.exe": "WhatsApp",
    "explorer.exe": "Проводник Windows",
}


def init_database():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            process_name TEXT,
            window_title TEXT,
            start_time TEXT,
            end_time TEXT,
            duration_seconds INTEGER
        )
    """)
    conn.commit()
    conn.close()


def save_session(process_name, window_title, start_time, end_time, duration_seconds):
    if duration_seconds < 1:
        return  # нечего сохранять
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO sessions (process_name, window_title, start_time, end_time, duration_seconds)
        VALUES (?, ?, ?, ?, ?)
    """, (process_name, window_title, start_time, end_time, duration_seconds))
    conn.commit()
    conn.close()


def get_active_window_info():
    hwnd = win32gui.GetForegroundWindow()
    window_title = win32gui.GetWindowText(hwnd)
    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    try:
        process = psutil.Process(pid)
        raw_name = process.name()
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        raw_name = "Неизвестно"
    return FRIENDLY_NAMES.get(raw_name, raw_name), window_title


def is_face_present(camera, face_cascade):
    """
    Делает снимок и проверяет лицо. Обёрнуто в try/except - если
    камера вдруг перестала отвечать посреди работы (например, её
    забрала другая программа), просто считаем, что лица не видно,
    вместо того чтобы уронить всю программу с ошибкой.
    """
    try:
        success, frame = camera.read()
        if not success:
            return False
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80)
        )
        return len(faces) > 0
    except cv2.error:
        return False


def main():
    init_database()

    face_cascade = cv2.CascadeClassifier(CASCADE_FILE)
    if face_cascade.empty():
        print(f"Не удалось загрузить '{CASCADE_FILE}'. Проверь, что файл в этой же папке.")
        return

    camera = cv2.VideoCapture(0)
    if not camera.isOpened():
        print("Не удалось открыть камеру.")
        return

    print("Трекер запущен в фоне. Камеру не увидишь - это нормально.")
    print("Останови нажатием Ctrl+C\n")

    current_process, current_title = get_active_window_info()
    window_start_time = datetime.now()
    active_seconds = 0
    consecutive_away = 0
    was_away = False

    try:
        while True:
            # --- Засекаем время ДО и ПОСЛЕ паузы, чтобы поймать провалы ---
            tick_start = datetime.now()
            time.sleep(1)
            tick_end = datetime.now()
            elapsed = (tick_end - tick_start).total_seconds()

            if elapsed > GAP_THRESHOLD_SECONDS:
                # Обнаружен провал во времени - комп спал, завис,
                # или процесс был приостановлен Windows.
                # Закрываем текущую сессию БЕЗ учёта времени провала,
                # и начинаем новую сессию с чистого листа.
                save_session(
                    process_name=current_process,
                    window_title=current_title,
                    start_time=window_start_time.strftime("%Y-%m-%d %H:%M:%S"),
                    end_time=tick_start.strftime("%Y-%m-%d %H:%M:%S"),
                    duration_seconds=active_seconds
                )
                gap_minutes = round(elapsed / 60, 1)
                print(f"Обнаружен провал во времени ({gap_minutes} мин) — не засчитано (сон/пауза компьютера).")

                current_process, current_title = get_active_window_info()
                window_start_time = tick_end
                active_seconds = 0
                consecutive_away = 0
                was_away = False
                continue  # переходим к следующей проверке, эту секунду не считаем

            # --- Обычная секунда - работаем как раньше ---
            new_process, new_title = get_active_window_info()
            face_present = is_face_present(camera, face_cascade)

            if new_process != current_process:
                save_session(
                    process_name=current_process,
                    window_title=current_title,
                    start_time=window_start_time.strftime("%Y-%m-%d %H:%M:%S"),
                    end_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    duration_seconds=active_seconds
                )
                if active_seconds >= 1:
                    print(f"Сохранено: '{current_process}' ({current_title}) — {active_seconds} сек")

                current_process = new_process
                current_title = new_title
                window_start_time = datetime.now()
                active_seconds = 0
            else:
                current_title = new_title

            if face_present:
                active_seconds += 1
                consecutive_away = 0
                if was_away:
                    print("Ты вернулся, таймер снова идёт.")
                    was_away = False
            else:
                consecutive_away += 1
                if consecutive_away >= 10 and not was_away:
                    print("Лицо не видно больше 10 секунд — время не считается.")
                    was_away = True

    except KeyboardInterrupt:
        save_session(
            process_name=current_process,
            window_title=current_title,
            start_time=window_start_time.strftime("%Y-%m-%d %H:%M:%S"),
            end_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            duration_seconds=active_seconds
        )
        print("\nТрекер остановлен. Данные сохранены.")

    finally:
        camera.release()


if __name__ == "__main__":
    main()