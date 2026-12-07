"""What the user should be reminded of now (Settings > Reminders).

* payments to make by hand that are due within the chosen number of days,
  or already overdue (automatic ones settle themselves and are left out);
* a card statement with something left to pay before its due day;
* a savings goal falling behind its target date.
"""

from __future__ import annotations

import datetime

CARD_DUE, PAYMENT, GOAL = "card", "payment", "goal"


def collect_reminders(today: datetime.date | None = None,
                      days: int | None = None) -> list[dict]:
    """[{kind, name, date, amount, overdue}] soonest first; [] when off."""
    from utils import preferences

    prefs = preferences.current()
    if not prefs.reminders:
        return []
    today = today or datetime.date.today()
    days = prefs.reminder_days if days is None else days
    items: list[dict] = []
    items.extend(_payments(today, days))
    items.extend(_cards(today, days))
    items.extend(_goals(today))
    items.extend(_price_alerts(today))
    items.sort(key=lambda item: item["date"])
    return items


def _price_alerts(today):
    """Target prices reached, by the last prices fetched (no network)."""
    from database.db import get_all_assets
    from services.asset_service import cached_portfolio
    from services.price_alert_service import triggered

    holdings = cached_portfolio(get_all_assets())
    return [
        {"kind": "alert", "name": hit["code"], "date": today.isoformat(),
         "amount": hit["price"], "overdue": False,
         "above": hit.get("above"), "below": hit.get("below")}
        for hit in triggered(holdings)
    ]


def _payments(today, days):
    from services.upcoming_service import collect_upcoming

    found = []
    for item in collect_upcoming(today, window_days=days):
        if item["automatic"] or item["income"] or not item["date"]:
            continue
        day = datetime.date.fromisoformat(item["date"][:10])
        found.append({
            "kind": PAYMENT, "name": item["name"], "date": day.isoformat(),
            "amount": item["amount"], "overdue": day < today,
        })
    return found


def _cards(today, days):
    from services.account_service import AccountService
    from services.card_service import card_statement

    found = []
    for account in AccountService.get_accounts():
        if account["account_type"] != "credit_card":
            continue
        statement = card_statement(account, today)
        if not statement or statement["left_to_pay"] <= 0:
            continue
        if statement["days_to_due"] > days:
            continue
        found.append({
            "kind": CARD_DUE, "name": account["name"], "date": statement["due"],
            "amount": statement["left_to_pay"],
            "minimum": statement["minimum_left"],
            "overdue": statement["days_to_due"] < 0,
        })
    return found


def _goals(today):
    """Goals whose saved share is behind the share of time that has passed."""
    from services.savings_service import STATUS_COMPLETED, SavingsService

    found = []
    for goal in SavingsService.get_goals():
        if goal.get("status") == STATUS_COMPLETED or not goal.get("target_date"):
            continue
        try:
            target = datetime.date.fromisoformat(str(goal["target_date"])[:10])
            started = datetime.date.fromisoformat(
                str(goal.get("created_at") or goal["target_date"])[:10])
        except ValueError:
            continue
        total = float(goal["target_amount"] or 0)
        saved = float(goal["current_amount"] or 0)
        if total <= 0 or saved >= total:
            continue
        span = max(1, (target - started).days)
        elapsed = min(span, max(0, (today - started).days))
        expected = total * elapsed / span
        if today > target or saved + 0.01 < expected * 0.9:
            found.append({
                "kind": GOAL, "name": goal["goal_name"], "date": target.isoformat(),
                "amount": round(max(0.0, expected - saved), 2),
                "overdue": today > target,
            })
    return found
