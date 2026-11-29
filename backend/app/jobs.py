"""Tiny in-process job runner with percent progress persisted to the DB. Errors are logged, never swallowed."""
import threading
import time
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor

from . import db

_pool = ThreadPoolExecutor(max_workers=2)
_locks: dict[str, threading.RLock] = {}


def project_lock(pid: str) -> threading.RLock:
    return _locks.setdefault(pid, threading.RLock())


def _upd(jid, **kw):
    with db.conn() as c:
        sets = ",".join(f"{k}=?" for k in kw) + ",updated=?"
        c.execute(f"UPDATE jobs SET {sets} WHERE id=?", (*kw.values(), time.time(), jid))


def start(pid: str, kind: str, fn) -> str:
    """fn(progress) where progress(percent, message). Returns job id."""
    jid = uuid.uuid4().hex[:10]
    with db.conn() as c:
        c.execute("INSERT INTO jobs(id,project_id,kind,status,percent,message,created,updated) VALUES(?,?,?,?,?,?,?,?)",
                  (jid, pid, kind, "queued", 0, "", time.time(), time.time()))

    def run():
        _upd(jid, status="running")
        try:
            fn(lambda p, m="": _upd(jid, percent=round(float(p), 1), message=m))
            _upd(jid, status="done", percent=100)
        except Exception as e:  # noqa: BLE001 - logged and surfaced
            db.log_error(pid, kind, f"{type(e).__name__}: {e}")
            _upd(jid, status="error", message=f"{type(e).__name__}: {e}")
            traceback.print_exc()

    _pool.submit(run)
    return jid


def get(jid: str) -> dict | None:
    with db.conn() as c:
        r = c.execute("SELECT * FROM jobs WHERE id=?", (jid,)).fetchone()
    return dict(r) if r else None


def for_project(pid: str) -> list[dict]:
    with db.conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM jobs WHERE project_id=? ORDER BY created DESC LIMIT 50", (pid,))]
