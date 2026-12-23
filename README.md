# Study Tracker

Measures how much time I really spend studying on my Windows laptop, and what I studied.

It combines two signals every second:
1. **Which program is active** (Chrome, VS Code, ...), read with `pywin32` and `psutil`.
2. **Is my face in front of the webcam?** (OpenCV Haar Cascade face detector).

A second counts as study time only when a face is visible. Sessions are saved to a local SQLite database, grouped into subjects (e.g. SAT Prep, Programming) by keywords in the window title, and shown on a web dashboard that also opens on a phone on the same Wi-Fi.

## How it works

```
Active window ─┐
               ├─> combined_tracker.py ─> sessions.db (SQLite) ─> app.py (Flask, JSON) ─> dashboard (HTML + Chart.js)
Webcam face ───┘
```

| File | Purpose |
| --- | --- |
| `combined_tracker.py` | Background tracker: window + webcam, writes sessions to the database |
| `app.py` | Flask server: groups sessions into subjects, serves `/api/stats` |
| `templates/index.html` | Dashboard page (day log, subjects, programs) |
| `view_stats.py` | Text summary of the database in the console |
| `camera_test.py` | Live video window showing the face detection (for testing) |
| `window_tracker.py` | Early prototype: window tracking only |
| `start_tracker.bat` | Starts the tracker at Windows login (edit the paths inside first) |
| `haarcascade_frontalface_default.xml` | Pre-trained face detector from OpenCV |

## Setup (Windows only)

```
pip install -r requirements.txt
```

## Run

```
python combined_tracker.py     # tracker, Ctrl+C to stop
python app.py                  # dashboard, open http://127.0.0.1:5000
python camera_test.py          # see the face detection live, press q to close
```

The camera works for one program at a time, so stop the tracker before running `camera_test.py`. `sessions.db` is created automatically on the first run.

## What it handles

- A new record starts only when the *program* changes, not the browser tab (tab titles can change every second).
- Time gaps over 5 seconds (laptop sleep, freeze) are not counted.
- Camera read errors do not crash the tracker.

## Known limitations

- A visible face is not the same as studying: talking to someone nearby still counts. Planned fix: head-direction check.
- The Haar Cascade misses faces in dim light, with glasses or a turned head.
- Subjects come from hand-written keywords in `SUBJECT_KEYWORDS` in `app.py`.
- The dashboard has no password. Only run it on a network you trust.
- The camera image is never saved, only the yes/no result is used.

## Next steps

Stronger face detector, head-direction check, one-week accuracy trial against a handwritten log, optional cloud-hosted dashboard.

## Notes

Built step by step with an AI assistant (Claude) as a learning project. I can explain every part of the code.
