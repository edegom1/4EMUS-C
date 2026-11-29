"""SQLite persistence (MVP). Schema is plain SQL so it ports to PostgreSQL/Supabase."""
import json
import sqlite3
import threading
import time
from contextlib import contextmanager

from .config import DB_PATH

_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects(
  id TEXT PRIMARY KEY, created REAL, data TEXT);
CREATE TABLE IF NOT EXISTS jobs(
  id TEXT PRIMARY KEY, project_id TEXT, kind TEXT, status TEXT,
  percent REAL DEFAULT 0, message TEXT DEFAULT '', created REAL, updated REAL);
CREATE TABLE IF NOT EXISTS errors(
  id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT, where_ TEXT, message TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS costs(
  id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT, provider TEXT, usd REAL, note TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS approvals(
  id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT, kind TEXT, budget_usd REAL, ts REAL);
"""


@contextmanager
def conn():
    with _lock:
        c = sqlite3.connect(DB_PATH, timeout=30)
        c.row_factory = sqlite3.Row
        try:
            yield c
            c.commit()
        finally:
            c.close()


def init():
    with conn() as c:
        c.executescript(SCHEMA)


def save_project(p: dict):
    with conn() as c:
        c.execute("INSERT OR REPLACE INTO projects(id,created,data) VALUES(?,?,?)",
                  (p["id"], p.get("created", time.time()), json.dumps(p, ensure_ascii=False)))


def load_project(pid: str) -> dict | None:
    with conn() as c:
        r = c.execute("SELECT data FROM projects WHERE id=?", (pid,)).fetchone()
    return json.loads(r["data"]) if r else None


def list_projects() -> list[dict]:
    with conn() as c:
        rows = c.execute("SELECT data FROM projects ORDER BY created DESC").fetchall()
    return [json.loads(r["data"]) for r in rows]


def log_error(pid: str, where: str, message: str):
    with conn() as c:
        c.execute("INSERT INTO errors(project_id,where_,message,ts) VALUES(?,?,?,?)",
                  (pid, where, message, time.time()))


def errors(pid: str) -> list[dict]:
    with conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM errors WHERE project_id=? ORDER BY id DESC LIMIT 100", (pid,))]
