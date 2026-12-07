"""The user's preferences: how things look and behave, never financial data.

Kept in the settings file under "preferences". The interface reads and
writes them through `app.preferences.PreferencesController`; services read
the current values from here (`current()`), so they stay free of Qt.

Every value is checked when it is loaded or set: a hand-edited or damaged
settings file falls back to the default for that one value instead of
stopping the application.
"""

from __future__ import annotations

import threading
from dataclasses import asdict, dataclass, field, fields

TEXT_SCALES = (1.0, 1.15, 1.3)
NUMBER_FORMATS = ("tr", "en")
AUTO_LOCK_MINUTES = (0, 1, 5, 15, 30, 60)
BACKUP_INTERVALS = ("off", "daily", "weekly", "monthly")
DASHBOARD_CARDS = ("balance", "upcoming", "budget", "goals", "payday", "recent")
DEFAULT_PERIODS = ("Bugün", "1 Hafta", "1 Ay", "1 Yıl")
SUMMARY_KINDS = ("off", "daily", "weekly")


def _default_gold():
    return {"GOLD-CEYREK": 1.604, "GOLD-YARIM": 3.208, "GOLD-TAM": 6.416}


@dataclass
class Preferences:
    text_scale: float = 1.0
    number_format: str = "tr"
    # The day the month starts for the user (their pay day): the overview's
    # month, the month-end forecast and the payday countdown follow it.
    payday: int = 1
    dashboard_cards: list = field(
        default_factory=lambda: ["balance", "upcoming", "budget", "recent"])
    default_period: str = "1 Ay"
    auto_lock_minutes: int = 0
    lock_on_minimize: bool = False
    backup_interval: str = "off"
    backup_folder: str = ""
    backup_keep: int = 5
    last_backup_at: str = ""
    reminders: bool = True
    reminder_days: int = 3
    gold_multipliers: dict = field(default_factory=_default_gold)
    insight_excluded_categories: list = field(default_factory=list)
    budget_rollover: bool = False
    tips_seen: bool = False
    scenario_return_percent: float = 0.0
    # Yearly inflation the user assumes (e.g. the latest TUFE); 0 turns the
    # "real" return off.
    inflation_percent: float = 0.0
    # Notifications (Settings > Notifications).
    notify: bool = True
    notify_desktop: bool = True
    notify_income: bool = True
    notify_automatic: bool = True
    notify_large_expense: bool = True
    large_expense_amount: float = 5000.0
    notify_budget: bool = True
    notify_summary: str = "weekly"
    notify_amounts: bool = True
    close_to_tray: bool = False
    start_with_windows: bool = False

    @classmethod
    def from_mapping(cls, raw) -> "Preferences":
        result = cls()
        if not isinstance(raw, dict):
            return result
        for item in fields(cls):
            if item.name in raw:
                try:
                    setattr(result, item.name, _check(item.name, raw[item.name]))
                except (TypeError, ValueError):
                    continue
        return result

    def as_mapping(self) -> dict:
        return asdict(self)


def _check(name, value):
    """The value if it is valid for `name`; ValueError otherwise."""
    if name == "text_scale":
        value = float(value)
        if value not in TEXT_SCALES:
            raise ValueError(name)
    elif name == "number_format":
        if value not in NUMBER_FORMATS:
            raise ValueError(name)
    elif name == "payday":
        value = int(value)
        if not 1 <= value <= 28:
            raise ValueError(name)
    elif name == "dashboard_cards":
        if not isinstance(value, list):
            raise ValueError(name)
        value = [card for card in value if card in DASHBOARD_CARDS]
        value = list(dict.fromkeys(value))
    elif name == "default_period":
        if value not in DEFAULT_PERIODS:
            raise ValueError(name)
    elif name == "auto_lock_minutes":
        value = int(value)
        if value not in AUTO_LOCK_MINUTES:
            raise ValueError(name)
    elif name in ("lock_on_minimize", "reminders", "budget_rollover",
                  "tips_seen", "notify", "notify_desktop", "notify_income",
                  "notify_automatic", "notify_large_expense", "notify_budget",
                  "notify_amounts", "close_to_tray", "start_with_windows"):
        if not isinstance(value, bool):
            raise ValueError(name)
    elif name == "backup_interval":
        if value not in BACKUP_INTERVALS:
            raise ValueError(name)
    elif name in ("backup_folder", "last_backup_at"):
        if not isinstance(value, str):
            raise ValueError(name)
    elif name == "backup_keep":
        value = int(value)
        if not 1 <= value <= 50:
            raise ValueError(name)
    elif name == "reminder_days":
        value = int(value)
        if not 0 <= value <= 14:
            raise ValueError(name)
    elif name == "gold_multipliers":
        if not isinstance(value, dict):
            raise ValueError(name)
        checked = _default_gold()
        for key, number in value.items():
            if key in checked:
                number = float(number)
                if not 0.1 <= number <= 50:
                    raise ValueError(name)
                checked[key] = number
        value = checked
    elif name == "insight_excluded_categories":
        if not isinstance(value, list) or not all(
            isinstance(item, str) for item in value
        ):
            raise ValueError(name)
    elif name == "large_expense_amount":
        value = float(value)
        if not 1 <= value <= 10 ** 9:
            raise ValueError(name)
    elif name == "notify_summary":
        if value not in SUMMARY_KINDS:
            raise ValueError(name)
    elif name == "inflation_percent":
        value = float(value)
        if not 0 <= value <= 500:
            raise ValueError(name)
    elif name == "scenario_return_percent":
        value = float(value)
        if not -50 <= value <= 200:
            raise ValueError(name)
    return value


_lock = threading.Lock()
_current = Preferences()


def current() -> Preferences:
    with _lock:
        return Preferences.from_mapping(_current.as_mapping())


def apply(preferences: Preferences) -> None:
    """Makes `preferences` the ones every part of the application sees."""
    global _current
    with _lock:
        _current = Preferences.from_mapping(preferences.as_mapping())
    _push_to_services(_current)


def _push_to_services(preferences: Preferences) -> None:
    from utils.formatters import set_decimal_separator

    set_decimal_separator("," if preferences.number_format == "tr" else ".")
    try:
        from services import asset_service
    except ImportError:  # pragma: no cover - services are always present
        return
    asset_service.GOLD_TYPE_MULTIPLIERS.update(preferences.gold_multipliers)


def load(store) -> Preferences:
    """Reads the preferences from the settings store and applies them."""
    preferences = Preferences.from_mapping(
        store.get("preferences") if store is not None else {})
    apply(preferences)
    return preferences


def save(store, preferences: Preferences) -> None:
    if store is not None:
        store.put("preferences", **preferences.as_mapping())
    apply(preferences)


def update(store, **changes) -> Preferences:
    """Checks and saves the given changes; raises ValueError on a bad one."""
    preferences = current()
    for name, value in changes.items():
        if not hasattr(preferences, name):
            raise ValueError(name)
        setattr(preferences, name, _check(name, value))
    save(store, preferences)
    return preferences
