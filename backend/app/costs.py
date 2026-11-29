"""Cost ledger + approval gate. Paid calls are impossible without an explicit approval."""
import time

from . import db


class ApprovalRequired(Exception):
    """Raised when a paid provider is called without (enough) user approval."""


def approve(project_id: str, kind: str, budget_usd: float):
    """The USER grants a budget for a kind of paid service ('replicate', 'anthropic', 'youtube')."""
    with db.conn() as c:
        c.execute("INSERT INTO approvals(project_id,kind,budget_usd,ts) VALUES(?,?,?,?)",
                  (project_id, kind, budget_usd, time.time()))


def approved_budget(project_id: str, kind: str) -> float:
    with db.conn() as c:
        r = c.execute("SELECT COALESCE(SUM(budget_usd),0) s FROM approvals WHERE project_id=? AND kind=?",
                      (project_id, kind)).fetchone()
    return float(r["s"])


def spent(project_id: str, kind: str | None = None) -> float:
    q = "SELECT COALESCE(SUM(usd),0) s FROM costs WHERE project_id=?"
    a: list = [project_id]
    if kind:
        q += " AND provider LIKE ?"
        a.append(kind + ":%")
    with db.conn() as c:
        return float(c.execute(q, a).fetchone()["s"])


def charge(project_id: str, provider: str, est_usd: float, note: str = ""):
    """Reserve+record the estimated cost; raise if no approved budget covers it."""
    kind = provider.split(":")[0]
    if approved_budget(project_id, kind) - spent(project_id, kind) < est_usd:
        raise ApprovalRequired(
            f"'{kind}' ücretli servisi için onaylı bütçe yetersiz (tahmini {est_usd:.2f} USD). "
            f"POST /api/projects/{project_id}/approvals ile bütçe onaylayın.")
    with db.conn() as c:
        c.execute("INSERT INTO costs(project_id,provider,usd,note,ts) VALUES(?,?,?,?,?)",
                  (project_id, provider, est_usd, note, time.time()))


def summary(project_id: str) -> dict:
    with db.conn() as c:
        rows = c.execute("SELECT provider, SUM(usd) usd, COUNT(*) n FROM costs WHERE project_id=? GROUP BY provider",
                         (project_id,)).fetchall()
        ap = c.execute("SELECT kind, SUM(budget_usd) b FROM approvals WHERE project_id=? GROUP BY kind",
                       (project_id,)).fetchall()
    return {"spent": [dict(r) for r in rows], "approved": {r["kind"]: r["b"] for r in ap},
            "total_usd": round(sum(r["usd"] for r in rows), 4)}
