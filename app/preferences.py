"""Controller for the user's preferences (Settings > Appearance, Overview,
Security, Backup, Reminders, Investments).

Every change is checked by `utils.preferences`, saved at once and applied to
the whole application; nothing here touches financial data.
"""

from __future__ import annotations

from PySide6.QtCore import Property, QObject, Signal, Slot

from app.language import later, say
from utils import preferences as prefs
from utils.logging_config import get_logger

_CARD_LABELS = {
    "balance": later("Balance and chart"),
    "upcoming": later("Coming up"),
    "budget": later("Budget left this month"),
    "goals": later("Savings goals"),
    "payday": later("Days to pay day"),
    "recent": later("Recent transactions"),
}
_INTERVAL_LABELS = (
    ("off", later("Off")),
    ("daily", later("Every day")),
    ("weekly", later("Every week")),
    ("monthly", later("Every month")),
)
_SCALE_LABELS = (
    (1.0, later("Normal")),
    (1.15, later("Large")),
    (1.3, later("Larger")),
)
_FORMAT_LABELS = (
    ("tr", "1.234,56"),
    ("en", "1,234.56"),
)


class PreferencesController(QObject):
    changed = Signal()
    formatChanged = Signal()

    def __init__(self, store, parent=None):
        super().__init__(parent)
        self._store = store
        self._prefs = prefs.load(store)
        self._message = ""

    # -- generic ---------------------------------------------------------------
    def _set(self, **changes) -> bool:
        try:
            self._prefs = prefs.update(self._store, **changes)
        except (TypeError, ValueError, OSError):
            get_logger().exception("Tercih kaydedilemedi")
            self._message = say("That setting could not be saved.")
            self.changed.emit()
            return False
        self._message = ""
        self.changed.emit()
        return True

    @Property(str, notify=changed)
    def message(self):
        return self._message

    # -- appearance ------------------------------------------------------------
    @Property(float, notify=changed)
    def textScale(self):
        return float(self._prefs.text_scale)

    @Property(str, notify=changed)
    def textScaleKey(self):
        return f"{float(self._prefs.text_scale):g}"

    @Property("QVariantList", notify=changed)
    def textScales(self):
        return [{"key": f"{value:g}", "label": say(label)} for value, label in _SCALE_LABELS]

    @Slot(str)
    def chooseTextScale(self, key):
        self._set(text_scale=round(float(key), 2))

    @Slot(float)
    def setTextScale(self, value):
        self._set(text_scale=round(float(value), 2))

    @Property(str, notify=changed)
    def numberFormat(self):
        return self._prefs.number_format

    @Property("QVariantList", constant=True)
    def numberFormats(self):
        return [{"key": key, "label": label} for key, label in _FORMAT_LABELS]

    @Slot(str)
    def setNumberFormat(self, value):
        if value != self._prefs.number_format and self._set(number_format=value):
            self.formatChanged.emit()

    # -- overview --------------------------------------------------------------
    @Property(int, notify=changed)
    def payday(self):
        return int(self._prefs.payday)

    @Slot(int)
    def setPayday(self, day):
        self._set(payday=int(day))

    @Property("QVariantList", notify=changed)
    def dashboardCards(self):
        """Every card, shown ones first in their order: {key, label, shown}."""
        shown = list(self._prefs.dashboard_cards)
        hidden = [key for key in prefs.DASHBOARD_CARDS if key not in shown]
        return [
            {"key": key, "label": say(_CARD_LABELS[key]), "shown": key in shown}
            for key in shown + hidden
        ]

    @Property("QVariantList", notify=changed)
    def shownCards(self):
        return list(self._prefs.dashboard_cards)

    @Slot(str, bool)
    def showCard(self, key, shown):
        cards = [card for card in self._prefs.dashboard_cards if card != key]
        if shown:
            cards.append(key)
        self._set(dashboard_cards=cards)

    @Slot(str, int)
    def moveCard(self, key, step):
        cards = list(self._prefs.dashboard_cards)
        if key not in cards:
            return
        index = cards.index(key)
        target = max(0, min(len(cards) - 1, index + int(step)))
        cards.insert(target, cards.pop(index))
        self._set(dashboard_cards=cards)

    @Property(str, notify=changed)
    def defaultPeriod(self):
        return self._prefs.default_period

    @Slot(str)
    def setDefaultPeriod(self, period):
        self._set(default_period=period)

    # -- security --------------------------------------------------------------
    @Property(int, notify=changed)
    def autoLockMinutes(self):
        return int(self._prefs.auto_lock_minutes)

    @Property("QVariantList", constant=True)
    def autoLockOptions(self):
        options = [{"key": 0, "label": say("Never")}]
        for minutes in prefs.AUTO_LOCK_MINUTES[1:]:
            label = say("After 1 minute") if minutes == 1 else say(
                "After {0} minutes", minutes)
            options.append({"key": minutes, "label": label})
        return options

    @Slot(int)
    def setAutoLockMinutes(self, minutes):
        self._set(auto_lock_minutes=int(minutes))

    @Property(bool, notify=changed)
    def lockOnMinimize(self):
        return bool(self._prefs.lock_on_minimize)

    @Slot(bool)
    def setLockOnMinimize(self, enabled):
        self._set(lock_on_minimize=bool(enabled))

    # -- backup ----------------------------------------------------------------
    @Property(str, notify=changed)
    def backupInterval(self):
        return self._prefs.backup_interval

    @Property("QVariantList", constant=True)
    def backupIntervals(self):
        return [{"key": key, "label": say(label)} for key, label in _INTERVAL_LABELS]

    @Property(str, notify=changed)
    def backupFolder(self):
        return self._prefs.backup_folder

    @Property(int, notify=changed)
    def backupKeep(self):
        return int(self._prefs.backup_keep)

    @Property(str, notify=changed)
    def lastBackup(self):
        return self._prefs.last_backup_at

    def set_backup(self, **changes) -> bool:
        return self._set(**changes)

    # -- reminders -------------------------------------------------------------
    @Property(bool, notify=changed)
    def reminders(self):
        return bool(self._prefs.reminders)

    @Slot(bool)
    def setReminders(self, enabled):
        self._set(reminders=bool(enabled))

    @Property(int, notify=changed)
    def reminderDays(self):
        return int(self._prefs.reminder_days)

    @Slot(int)
    def setReminderDays(self, days):
        self._set(reminder_days=int(days))

    # -- investments and planning ---------------------------------------------
    @Property("QVariantMap", notify=changed)
    def goldMultipliers(self):
        from utils.formatters import current_decimal_separator

        mark = current_decimal_separator()
        return {
            key: f"{value:g}".replace(".", mark)
            for key, value in self._prefs.gold_multipliers.items()
        }

    @Slot(str, str)
    def setGoldMultiplier(self, code, text):
        from utils.formatters import parse_amount

        try:
            value = parse_amount(text, max_decimals=4)
        except ValueError:
            self._message = say("Enter the grams of gold as a number, for example 1,604.")
            self.changed.emit()
            return
        multipliers = dict(self._prefs.gold_multipliers)
        multipliers[code] = value
        if not self._set(gold_multipliers=multipliers):
            return

    @Slot()
    def resetGoldMultipliers(self):
        self._set(gold_multipliers=prefs._default_gold())

    @Property(bool, notify=changed)
    def budgetRollover(self):
        return bool(self._prefs.budget_rollover)

    @Slot(bool)
    def setBudgetRollover(self, enabled):
        self._set(budget_rollover=bool(enabled))

    @Property("QVariantList", notify=changed)
    def insightExcluded(self):
        return list(self._prefs.insight_excluded_categories)

    @Slot(str, bool)
    def setInsightExcluded(self, category, excluded):
        current = [c for c in self._prefs.insight_excluded_categories if c != category]
        if excluded:
            current.append(category)
        self._set(insight_excluded_categories=current)

    @Property(str, notify=changed)
    def inflationText(self):
        value = float(self._prefs.inflation_percent)
        return f"{value:g}".replace(".", ",") if value else ""

    @Slot(str)
    def setInflation(self, text):
        from utils.formatters import parse_amount

        try:
            value = parse_amount(text) if (text or "").strip() else 0.0
        except ValueError:
            self._message = say("Enter the yearly inflation as a percentage, for example 32,9.")
            self.changed.emit()
            return
        self._set(inflation_percent=value)

    @Property(float, notify=changed)
    def scenarioReturn(self):
        return float(self._prefs.scenario_return_percent)

    @Slot(float)
    def setScenarioReturn(self, percent):
        self._set(scenario_return_percent=float(percent))

    @Property(bool, notify=changed)
    def tipsSeen(self):
        return bool(self._prefs.tips_seen)

    @Slot()
    def dismissTips(self):
        self._set(tips_seen=True)


    # -- notifications -------------------------------------------------------------
    @Property("QVariantMap", notify=changed)
    def notifications(self):
        p = self._prefs
        return {
            "on": p.notify, "desktop": p.notify_desktop, "income": p.notify_income,
            "automatic": p.notify_automatic, "large": p.notify_large_expense,
            "budget": p.notify_budget, "amounts": p.notify_amounts,
            "summary": p.notify_summary,
            "largeAmount": format_plain(p.large_expense_amount),
        }

    @Slot(str, bool)
    def setNotify(self, key, enabled):
        names = {
            "on": "notify", "desktop": "notify_desktop", "income": "notify_income",
            "automatic": "notify_automatic", "large": "notify_large_expense",
            "budget": "notify_budget", "amounts": "notify_amounts",
        }
        if key in names:
            self._set(**{names[key]: bool(enabled)})

    @Property("QVariantList", constant=True)
    def summaryKinds(self):
        return [{"key": "off", "label": say("Off")},
                {"key": "daily", "label": say("Every evening")},
                {"key": "weekly", "label": say("Every Monday")}]

    @Slot(str)
    def setSummary(self, kind):
        self._set(notify_summary=kind)

    @Slot(str)
    def setLargeAmount(self, text):
        from utils.formatters import parse_amount

        try:
            value = parse_amount(text, max_decimals=2)
        except ValueError:
            self._message = say("Enter the amount as a number, for example 5.000.")
            self.changed.emit()
            return
        self._set(large_expense_amount=value)

    @Property(bool, notify=changed)
    def closeToTray(self):
        return bool(self._prefs.close_to_tray)

    @Slot(bool)
    def setCloseToTray(self, enabled):
        self._set(close_to_tray=bool(enabled))

    @Property(bool, notify=changed)
    def startWithWindows(self):
        return bool(self._prefs.start_with_windows)

    @Property(bool, constant=True)
    def canStartWithWindows(self):
        import sys

        return sys.platform == "win32" and bool(getattr(sys, "frozen", False))

    @Slot(bool)
    def setStartWithWindows(self, enabled):
        from app.notify import set_start_with_windows

        try:
            if set_start_with_windows(bool(enabled)):
                self._set(start_with_windows=bool(enabled))
        except OSError:
            get_logger().exception("Windows ile başlatma ayarlanamadı")
            self._message = say("That setting could not be saved.")
            self.changed.emit()


def format_plain(value) -> str:
    from app.controllers import format_amount

    text = format_amount(value)
    return text[:-3] if text.endswith((",00", ".00")) else text
