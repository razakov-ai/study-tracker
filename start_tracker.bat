@echo off
REM Этот файл запускает трекер учёбы.
REM cd /d - переходит в папку проекта (не важно, откуда запущен .bat)
cd /d "C:\Users\user\Desktop\study_tracker"

REM Запускаем трекер тем же Python, что ты используешь обычно
"C:\Users\user\AppData\Local\Programs\Python\Python313\python.exe" combined_tracker.py

REM pause оставляет окно открытым, если трекер вдруг завершится
REM с ошибкой - чтобы успеть прочитать, что написано
pause