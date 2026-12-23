"""
ШАГ 3 (тест), версия без mediapipe: используем детектор лиц,
который уже встроен в opencv-python (Haar Cascade).
Ничего дополнительно ставить не нужно, кроме opencv-python.

Откроется окошко с видео с камеры. Если лицо найдено - вокруг него
нарисуется рамка. Если ты отойдёшь от камеры или отвернёшься - рамка
пропадёт.

Чтобы закрыть окно - нажми клавишу 'q' пока оно активно.
"""

import cv2


def main():
    # Файл haarcascade_frontalface_default.xml - это "заранее натренированный"
    # классификатор для поиска лиц анфас. Он должен лежать в той же папке,
    # что и этот скрипт (скачай его отдельно, если ещё не скачал).
    cascade_path = "haarcascade_frontalface_default.xml"
    face_cascade = cv2.CascadeClassifier(cascade_path)

    if face_cascade.empty():
        print(f"Не удалось загрузить файл '{cascade_path}'.")
        print("Убедись, что он лежит в той же папке, что и этот скрипт.")
        return

    # cv2.VideoCapture(0) - открывает камеру с номером 0 (обычно встроенная).
    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("Не удалось открыть камеру. Проверь, не занята ли она другой программой.")
        return

    print("Камера запущена. Нажми 'q' в открывшемся окне, чтобы выйти.")

    while True:
        success, frame = camera.read()
        if not success:
            print("Не удалось получить кадр с камеры.")
            break

        # Детектор лиц работает быстрее и надёжнее на чёрно-белой картинке,
        # поэтому конвертируем кадр в оттенки серого
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # detectMultiScale ищет лица на кадре и возвращает список
        # найденных прямоугольников (x, y, ширина, высота) - по одному
        # на каждое найденное лицо
        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,   # насколько уменьшать картинку на каждом шаге поиска
            minNeighbors=5,    # чем больше - тем меньше ложных срабатываний
            minSize=(80, 80)   # игнорировать слишком маленькие "лица" (шум)
        )

        if len(faces) > 0:
            # Рисуем зелёный прямоугольник вокруг каждого найденного лица
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            status_text = "Лицо обнаружено"
            color = (0, 255, 0)
        else:
            status_text = "Лицо НЕ обнаружено"
            color = (0, 0, 255)

        cv2.putText(frame, status_text, (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)

        cv2.imshow("Тест камеры", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
