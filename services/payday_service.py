"""The user's own month: from one pay day to the next.

Many salaries arrive on the 15th, not the 1st. The overview's "month", the
month-end forecast and the pay-day countdown follow the day the user chose
(Settings > Overview > Pay day); with the default of 1 they are calendar
months, as before.
"""

from __future__ import annotations

import calendar
import datetime


def _on_day(year: int, month: int, day: int) -> datetime.date:
    return datetime.date(year, month, min(day, calendar.monthrange(year, month)[1]))


def last_payday(today: datetime.date, payday: int) -> datetime.date:
    """The most recent pay day on or before `today`."""
    this_month = _on_day(today.year, today.month, payday)
    if this_month <= today:
        return this_month
    year, month = (today.year - 1, 12) if today.month == 1 else (
        today.year, today.month - 1)
    return _on_day(year, month, payday)


def next_payday(today: datetime.date, payday: int) -> datetime.date:
    """The first pay day after `today`."""
    this_month = _on_day(today.year, today.month, payday)
    if this_month > today:
        return this_month
    year, month = (today.year + 1, 1) if today.month == 12 else (
        today.year, today.month + 1)
    return _on_day(year, month, payday)


def payday_summary(today: datetime.date | None = None,
                   payday: int | None = None) -> dict:
    """How long the money in the accounts has to last until the next pay day.

    Returns {next_payday, days_left, cash, committed, free, per_day}:
    `committed` is what is already due before then (recurring payments,
    automatic installments and savings, pending transactions), `free` the
    cash less that, and `per_day` what can be spent each day.
    """
    from services.account_service import AccountService
    from services.upcoming_service import collect_upcoming
    from utils import preferences

    today = today or datetime.date.today()
    payday = payday or preferences.current().payday
    upcoming_day = next_payday(today, payday)
    days_left = max(1, (upcoming_day - today).days)
    cash = float(AccountService.get_net_worth().get("cash") or 0)
    committed = 0.0
    for item in collect_upcoming(today, window_days=days_left - 1):
        if item["income"] or item["amount"] is None:
            continue
        try:
            due = datetime.date.fromisoformat(str(item["date"])[:10])
        except ValueError:
            continue
        if due < upcoming_day:
            committed += float(item["amount"])
    free = cash - committed
    return {
        "next_payday": upcoming_day.isoformat(),
        "days_left": days_left,
        "cash": round(cash, 2),
        "committed": round(committed, 2),
        "free": round(free, 2),
        "per_day": round(free / days_left, 2) if free > 0 else 0.0,
    }
