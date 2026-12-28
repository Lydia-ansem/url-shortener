# URL Shortener REST API with Validation

A small URL shortener built with Python, FastAPI and SQLite for a GDGC university challenge.
It includes a simple web page to create short links and check their clicks.

## Features
- Accepts only valid HTTP and HTTPS URLs
- Creates unique 6-character codes (a-z, A-Z, 0-9)
- Redirects with 302 and counts clicks
- Returns errors as JSON: `{"error": "message"}`

## Run it on Windows
1. Install [Python](https://www.python.org/downloads/) 3.10 or newer and tick "Add Python to PATH".
2. Open this folder (the one with `main.py`) in VS Code, then open **Terminal > New Terminal**.
3. Run these commands one at a time:

```
python -m venv venv
venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python -m uvicorn main:app --reload
```

4. Open http://127.0.0.1:8000 in your browser (API documentation: http://127.0.0.1:8000/docs).
5. Press `Ctrl+C` in the terminal to stop.

Next time, only the last command is needed.

## Endpoints
| Method | Path | Success | Errors |
|---|---|---|---|
| POST | `/api/shorten` with `{"url": "..."}` | 201 | 400 invalid URL or body |
| GET | `/{code}` | 302 redirect | 404 unknown code |
| GET | `/{code}/stats` | 200 | 404 unknown code |

## How codes stay unique
The code is the primary key in the database. If a random code already exists,
SQLite refuses it and the app generates another one.
