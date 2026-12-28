import secrets
import sqlite3
import string
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException

# Files are found next to main.py
FOLDER = Path(__file__).parent
DATABASE = FOLDER / "urls.db"

# Characters used in short codes: a-z, A-Z and 0-9
CHARACTERS = string.ascii_letters + string.digits

app = FastAPI(title="URL Shortener")


def run_query(query, values=()):
    """Run one SQL query and return the first row (or None)."""
    connection = sqlite3.connect(DATABASE)
    try:
        with connection:  # saves (commits) the changes
            return connection.execute(query, values).fetchone()
    finally:
        connection.close()


# Create the table when the application starts.
# PRIMARY KEY means the database never accepts the same code twice.
run_query(
    """CREATE TABLE IF NOT EXISTS urls (
        code TEXT PRIMARY KEY,
        url TEXT NOT NULL,
        clicks INTEGER NOT NULL DEFAULT 0
    )"""
)


class LongUrl(BaseModel):
    """The JSON we expect: {"url": "https://..."}"""
    url: str


def is_valid_url(url):
    """Accept only complete http:// or https:// addresses."""
    if len(url) > 2048:
        return False
    # No spaces or invisible characters
    if any(c.isspace() or not c.isprintable() for c in url):
        return False
    try:
        parts = urlparse(url)
        parts.port  # raises ValueError if the port is wrong
    except ValueError:
        return False
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return False
    # The domain may only contain letters, numbers and - . _ :
    return all(c.isalnum() or c in "-._:" for c in parts.hostname)


def make_code():
    """Return a random 6-character code."""
    return "".join(secrets.choice(CHARACTERS) for _ in range(6))


def find_url(code):
    """Return (url, clicks), or raise a 404 error."""
    row = run_query("SELECT url, clicks FROM urls WHERE code = ?", (code,))
    if row is None:
        raise HTTPException(404, "Short code not found")
    return row


# All errors have the same shape: {"error": "message"}
@app.exception_handler(HTTPException)
def http_error(request: Request, error: HTTPException):
    return JSONResponse({"error": error.detail}, status_code=error.status_code)


# FastAPI uses 422 for a bad request body. The challenge asks for 400.
@app.exception_handler(RequestValidationError)
def body_error(request: Request, error: RequestValidationError):
    return JSONResponse(
        {"error": 'Send JSON like {"url": "https://example.com"}'},
        status_code=400,
    )


@app.get("/")
def home_page():
    return FileResponse(FOLDER / "static" / "index.html")


@app.post("/api/shorten", status_code=201)
def shorten(data: LongUrl, request: Request):
    url = data.url.strip()
    if not is_valid_url(url):
        raise HTTPException(400, "Invalid URL. It must start with http:// or https://")

    # If the code is already used, SQLite refuses it and we try another one
    while True:
        code = make_code()
        try:
            run_query("INSERT INTO urls (code, url) VALUES (?, ?)", (code, url))
            break
        except sqlite3.IntegrityError:
            continue

    return {"code": code, "short_url": str(request.base_url) + code, "url": url}


@app.get("/{code}/stats")
def stats(code: str):
    url, clicks = find_url(code)
    return {"code": code, "url": url, "clicks": clicks}


@app.get("/{code}")
def redirect(code: str):
    url, _ = find_url(code)
    run_query("UPDATE urls SET clicks = clicks + 1 WHERE code = ?", (code,))
    return RedirectResponse(url, status_code=302)
