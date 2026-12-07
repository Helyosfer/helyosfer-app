"""A credit card's statement: what was billed, when it is due, the least
that may be paid, and what is still to pay.

Worked out from the card's own ledger: the debt at the end of the last
statement day is the statement balance; what was paid into the card after
it reduces what is left to pay.

Minimum payment follows the BDDK rule as of 2026: 20 % of the statement
balance for a card limit up to 50.000 TL, 40 % above it.
"""

from __future__ import annotations

import calendar
import datetime

from database.db import ACCOUNT, get_connection

DEFAULT_DAYS_TO_DUE = 10
MINIMUM_LOW, MINIMUM_HIGH, HIGH_LIMIT = 0.20, 0.40, 50_000


def _on_day(year, month, day):
    return datetime.date(year, month, min(int(day), calendar.monthrange(year, month)[1]))


def last_statement_day(statement_day: int, today: datetime.date) -> datetime.date:
    this_month = _on_day(today.year, today.month, statement_day)
    if this_month <= today:
        return this_month
    year, month = (today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1)
    return _on_day(year, month, statement_day)


def due_date(statement: datetime.date, due_day: int | None) -> datetime.date:
    """The payment date for a statement: the given day after it, or ten days on."""
    if not due_day:
        return statement + datetime.timedelta(days=DEFAULT_DAYS_TO_DUE)
    candidate = _on_day(statement.year, statement.month, due_day)
    if candidate <= statement:
        year, month = (statement.year + 1, 1) if statement.month == 12 else (
            statement.year, statement.month + 1)
        candidate = _on_day(year, month, due_day)
    return candidate


def minimum_payment(statement_debt: float, credit_limit: float) -> float:
    rate = MINIMUM_HIGH if float(credit_limit or 0) > HIGH_LIMIT else MINIMUM_LOW
    return round(max(0.0, statement_debt) * rate, 2)


def card_statement(card: dict, today: datetime.date | None = None) -> dict | None:
    """{statement, due, statement_debt, paid, left_to_pay, minimum,
    minimum_left, days_to_due} for a card with a statement day, else None."""
    statement_day = card.get("statement_date")
    if not statement_day:
        return None
    today = today or datetime.date.today()
    statement = last_statement_day(int(statement_day), today)
    boundary = f"{statement.isoformat()} 23:59:59"
    conn = get_connection()
    try:
        before = conn.execute(
            "SELECT IFNULL(SUM(delta), 0) FROM balance_events"
            " WHERE entity_type = ? AND entity_id = ? AND ts <= ?",
            (ACCOUNT, int(card["id"]), boundary),
        ).fetchone()[0]
        paid = conn.execute(
            "SELECT IFNULL(SUM(delta), 0) FROM balance_events"
            " WHERE entity_type = ? AND entity_id = ? AND ts > ? AND delta > 0",
            (ACCOUNT, int(card["id"]), boundary),
        ).fetchone()[0]
    finally:
        conn.close()
    statement_debt = round(max(0.0, -float(before or 0)), 2)
    paid = round(float(paid or 0), 2)
    left = round(max(0.0, statement_debt - paid), 2)
    minimum = minimum_payment(statement_debt, card.get("credit_limit") or 0)
    due = due_date(statement, card.get("due_day"))
    return {
        "statement": statement.isoformat(),
        "due": due.isoformat(),
        "statement_debt": statement_debt,
        "paid": paid,
        "left_to_pay": left,
        "minimum": minimum,
        "minimum_left": round(max(0.0, minimum - paid), 2),
        "days_to_due": (due - today).days,
    }


def set_due_day(card_id: int, day: int | None) -> None:
    if day is not None and not 1 <= int(day) <= 31:
        raise ValueError("Son ödeme günü 1 ile 31 arasında olmalıdır.")
    conn = get_connection()
    try:
        cursor = conn.execute(
            "UPDATE accounts SET due_day = ? WHERE id = ? AND account_type = 'credit_card'",
            (int(day) if day else None, int(card_id)),
        )
        conn.commit()
        if cursor.rowcount != 1:
            raise ValueError("Kredi kartı bulunamadı.")
    finally:
        conn.close()
