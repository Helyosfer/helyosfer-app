"""What Helyosfer tells the user about, and remembers having told.

A check (`run_checks`) looks at what changed since the last one and keeps a
notification for each thing worth telling, once:

* money that came in (an income, a salary);
* a payment the application took by itself (a recurring payment, an
  automatic installment);
* a spending at or above the amount the user chose;
* a budget category passing its warning level, and passing its plan;
* the reminders (`reminder_service`): payments to make by hand, card
  statements due, goals behind, target prices reached;
* a daily or weekly summary of what came in and went out.

New transactions are found by their row id, so a record typed in the past
is told about as well, and nothing is told twice. A burst of new rows (a CSV
import, months of automatic payments made up for at once) becomes one
summary instead of dozens of notices.

What a notification says (names, amounts) is stored encrypted, like the
records it is about. It is stored as a kind and its values, not as text, so
it reads in the interface language at the time it is shown.
"""

from __future__ import annotations

import datetime
import json

from database.db import (
    COMPLETED_TX, COMPLETED_TX_T, SECRET_KEY, managed_connection, real_flow_sql,
)
from utils.crypto import decrypt, encrypt
from utils.errors import DecryptionError

INCOME, AUTOMATIC, LARGE, BUDGET, REMINDER, SUMMARY, BATCH = (
    "income", "automatic", "large_expense", "budget", "reminder", "summary",
    "batch",
)
BATCH_LIMIT = 5
KEEP = 200
_AUTOMATIC_MARKS = (" (Otomatik)", " (Otomatik Taksit Ödemesi)")


def _ensure(conn) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS notifications ("
        " id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " created_at TEXT NOT NULL,"
        " kind TEXT NOT NULL,"
        " dedupe_key TEXT NOT NULL UNIQUE,"
        " payload TEXT NOT NULL,"
        " section TEXT NOT NULL DEFAULT '',"
        " is_read INTEGER NOT NULL DEFAULT 0,"
        " delivered INTEGER NOT NULL DEFAULT 0)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS notification_state ("
        " name TEXT PRIMARY KEY, value TEXT NOT NULL)"
    )


def _state(conn, name, default=None):
    row = conn.execute(
        "SELECT value FROM notification_state WHERE name = ?", (name,)
    ).fetchone()
    return row[0] if row else default


def _set_state(conn, name, value) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO notification_state(name, value) VALUES (?, ?)",
        (name, str(value)),
    )


def _add(conn, kind, key, values, section, now) -> bool:
    """Keeps one notification; False when one with this key exists."""
    cursor = conn.execute(
        "INSERT OR IGNORE INTO notifications"
        " (created_at, kind, dedupe_key, payload, section)"
        " VALUES (?, ?, ?, ?, ?)",
        (now.isoformat(timespec="seconds"), kind, key,
         encrypt(json.dumps(values, ensure_ascii=False), SECRET_KEY), section),
    )
    return cursor.rowcount == 1


# -- checks ----------------------------------------------------------------------
def _new_transactions(conn, prefs, now) -> None:
    last = _state(conn, "last_transaction_id")
    top = conn.execute("SELECT IFNULL(MAX(id), 0) FROM transactions").fetchone()[0]
    if last is None:
        # The first check starts from here; the past is not news.
        _set_state(conn, "last_transaction_id", top)
        return
    rows = conn.execute(
        "SELECT t.id, t.amount, t.type, t.category, t.description,"
        " t.transaction_date, a.name AS account"
        " FROM transactions t LEFT JOIN accounts a ON a.id = t.account_id"
        f" WHERE t.id > ? AND {COMPLETED_TX_T}"
        f" AND {real_flow_sql('t')} ORDER BY t.id",
        (int(last),),
    ).fetchall()
    _set_state(conn, "last_transaction_id", top)
    found = []
    for row in rows:
        try:
            amount = float(decrypt(str(row["amount"]), SECRET_KEY))
            text = decrypt(row["description"], SECRET_KEY) if row["description"] else ""
        except (DecryptionError, ValueError, TypeError):
            continue
        found.append((row, amount, text))
    if len(found) > BATCH_LIMIT:
        income = sum(a for r, a, _t in found if r["type"] in ("income", "Gelir"))
        expense = sum(a for r, a, _t in found if r["type"] not in ("income", "Gelir"))
        _add(conn, BATCH, f"batch:{found[0][0]['id']}-{found[-1][0]['id']}",
             {"count": len(found), "income": round(income, 2),
              "expense": round(expense, 2)}, "transactions", now)
        return
    for row, amount, text in found:
        values = {"amount": round(amount, 2), "text": text or row["category"] or "",
                  "category": row["category"] or "", "account": row["account"] or ""}
        if row["type"] in ("income", "Gelir"):
            if prefs.notify_income:
                _add(conn, INCOME, f"tx:{row['id']}", values, "transactions", now)
        elif text.endswith(_AUTOMATIC_MARKS):
            if prefs.notify_automatic:
                _add(conn, AUTOMATIC, f"tx:{row['id']}", values, "transactions", now)
        elif prefs.notify_large_expense and amount >= prefs.large_expense_amount:
            _add(conn, LARGE, f"tx:{row['id']}", values, "transactions", now)


def _budget(conn, prefs, now) -> None:
    if not prefs.notify_budget:
        return
    from services.budget_service import get_category_budget_progress

    month = f"{now.year:04d}-{now.month:02d}"
    for item in get_category_budget_progress(now.month, now.year):
        planned = float(item["planned"])
        if planned <= 0:
            continue
        ratio = float(item["actual"]) / planned
        warning = int(item.get("alert_threshold_pct") or 80)
        for level in (100, warning):
            if ratio * 100 >= level:
                _add(conn, BUDGET, f"budget:{month}:{item['category']}:{level}",
                     {"category": item["category"], "level": level,
                      "spent": float(item["actual"]), "planned": planned},
                     "tools", now)
                break


def _reminders(conn, now) -> None:
    from services.reminder_service import collect_reminders

    for item in collect_reminders(now.date()):
        _add(conn, REMINDER,
             f"rem:{item['kind']}:{item['name']}:{item['date']}:{now.date()}",
             {key: item.get(key) for key in
              ("kind", "name", "date", "amount", "minimum", "overdue")},
             {"card": "cards", "goal": "savings", "alert": "assets"}.get(
                 item["kind"], "subscriptions"), now)


def _summary(conn, prefs, now) -> None:
    kind = prefs.notify_summary
    if kind == "off":
        return
    today = now.date()
    if kind == "daily":
        if now.hour < 20:
            return
        start, end, key = today, today, f"summary:day:{today}"
    else:
        # On Monday, for the week that ended.
        if today.weekday() != 0:
            return
        end = today - datetime.timedelta(days=1)
        start = end - datetime.timedelta(days=6)
        key = f"summary:week:{start}"
    if conn.execute("SELECT 1 FROM notifications WHERE dedupe_key = ?",
                    (key,)).fetchone():
        return
    rows = conn.execute(
        "SELECT amount, type FROM transactions"
        f" WHERE date(transaction_date) BETWEEN ? AND ? AND {COMPLETED_TX}"
        f" AND {real_flow_sql()}",
        (start.isoformat(), end.isoformat()),
    ).fetchall()
    if not rows:
        # A quiet period needs no summary.
        return
    income = expense = 0.0
    for row in rows:
        try:
            amount = float(decrypt(str(row["amount"]), SECRET_KEY))
        except (DecryptionError, ValueError, TypeError):
            continue
        if row["type"] in ("income", "Gelir"):
            income += amount
        else:
            expense += amount
    _add(conn, SUMMARY, key,
         {"period": kind, "from": start.isoformat(), "to": end.isoformat(),
          "income": round(income, 2), "expense": round(expense, 2),
          "count": len(rows)}, "overview", now)


def run_checks(now: datetime.datetime | None = None) -> list[dict]:
    """Keeps the notifications due now; returns the ones not yet delivered."""
    from utils import preferences

    prefs = preferences.current()
    now = now or datetime.datetime.now()
    with managed_connection() as conn:
        _ensure(conn)
        conn.commit()
        if prefs.notify:
            # Committed after each step: the next ones read through other
            # connections (some of which create their tables), which an open
            # write transaction here would keep waiting.
            _new_transactions(conn, prefs, now)
            conn.commit()
            _budget(conn, prefs, now)
            conn.commit()
            if prefs.reminders:
                _reminders(conn, now)
                conn.commit()
            _summary(conn, prefs, now)
        conn.execute(
            "DELETE FROM notifications WHERE id NOT IN"
            " (SELECT id FROM notifications ORDER BY id DESC LIMIT ?)", (KEEP,))
        conn.commit()
        return _read(conn, "WHERE delivered = 0")


def _read(conn, where="", limit=None) -> list[dict]:
    sql = ("SELECT id, created_at, kind, payload, section, is_read, delivered"
           f" FROM notifications {where} ORDER BY id DESC")
    if limit:
        sql += f" LIMIT {int(limit)}"
    found = []
    for row in conn.execute(sql).fetchall():
        try:
            values = json.loads(decrypt(row["payload"], SECRET_KEY))
        except (DecryptionError, ValueError, TypeError):
            continue
        found.append({
            "id": row["id"], "created_at": row["created_at"], "kind": row["kind"],
            "values": values, "section": row["section"],
            "read": bool(row["is_read"]), "delivered": bool(row["delivered"]),
        })
    return found


def recent(limit: int = 50) -> list[dict]:
    with managed_connection() as conn:
        _ensure(conn)
        return _read(conn, limit=limit)


def unread_count() -> int:
    with managed_connection() as conn:
        _ensure(conn)
        return conn.execute(
            "SELECT COUNT(*) FROM notifications WHERE is_read = 0").fetchone()[0]


def mark_delivered(ids) -> None:
    ids = [int(i) for i in ids]
    if not ids:
        return
    with managed_connection() as conn:
        _ensure(conn)
        conn.executemany("UPDATE notifications SET delivered = 1 WHERE id = ?",
                         [(i,) for i in ids])
        conn.commit()


def mark_all_read() -> None:
    with managed_connection() as conn:
        _ensure(conn)
        conn.execute("UPDATE notifications SET is_read = 1, delivered = 1")
        conn.commit()


def clear() -> None:
    with managed_connection() as conn:
        _ensure(conn)
        conn.execute("DELETE FROM notifications")
        conn.commit()
