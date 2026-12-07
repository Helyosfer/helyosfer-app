"""Delivering notifications: the bell in the rail, and Windows' own notices.

The engine (`services.notification_service`) decides what is worth telling;
this controller runs it in the background, turns each notification into
text in the interface language, shows the new ones as Windows notifications
through the tray icon, and keeps the list behind the bell.
"""

from __future__ import annotations

import datetime
import os
import sys

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from app.controllers import format_amount, short_date
from app.language import say, tr
from services.background_task_manager import BackgroundTaskManager
from utils import preferences
from utils.logging_config import get_logger


def _money(value) -> str:
    return f"{format_amount(value or 0)} ₺"


def describe(item: dict, amounts: bool = True) -> tuple[str, str]:
    """(title, body) of a notification, in the interface language.

    With `amounts` off nothing financial is in the text: a notice on the
    screen can be read over the user's shoulder.
    """
    kind, v = item["kind"], item["values"]

    def m(value):
        return _money(value) if amounts else ""

    if kind == "income":
        return say("Money came in"), " · ".join(
            part for part in (m(v.get("amount")), v.get("text") if amounts else
                              tr(v.get("category", "")), v.get("account")) if part)
    if kind == "automatic":
        return say("Automatic payment taken"), " · ".join(
            part for part in (v.get("text") if amounts else tr(v.get("category", "")),
                              m(v.get("amount"))) if part)
    if kind == "large_expense":
        return say("Large spending"), " · ".join(
            part for part in (m(v.get("amount")), v.get("text") if amounts else
                              tr(v.get("category", ""))) if part)
    if kind == "batch":
        body = say("{0} new transactions", v.get("count", 0))
        if amounts:
            body += "  ·  " + say("in {0}", m(v.get("income"))) + "  ·  " + say(
                "out {0}", m(v.get("expense")))
        return say("New transactions"), body
    if kind == "budget":
        category = tr(v.get("category", ""))
        if v.get("level", 0) >= 100:
            title = say("Over budget: {0}", category)
        else:
            title = say("{0} has used {1} % of its budget", category, v.get("level"))
        body = say("{0} spent of {1}", m(v.get("spent")), m(v.get("planned"))) if amounts else ""
        return title, body
    if kind == "reminder":
        sub = v.get("kind")
        when = short_date(v.get("date", ""))
        if sub == "card":
            return say("Card statement due"), say(
                "{0}: due {1}", v.get("name"), when) + (
                "  ·  " + say("{0} left to pay", m(v.get("amount"))) if amounts else "")
        if sub == "goal":
            return say("Savings goal behind"), v.get("name", "")
        if sub == "alert":
            return say("Target price reached"), v.get("name", "") + (
                "  ·  " + m(v.get("amount")) if amounts else "")
        return say("Payment to make"), say("{0}: due {1}", v.get("name"), when) + (
            "  ·  " + m(v.get("amount")) if amounts else "")
    if kind == "summary":
        title = say("Today") if v.get("period") == "daily" else say("Last week")
        if not amounts:
            return title, say("{0} transactions", v.get("count", 0))
        net = (v.get("income") or 0) - (v.get("expense") or 0)
        return title, say("in {0}", m(v.get("income"))) + "  ·  " + say(
            "out {0}", m(v.get("expense"))) + "  ·  " + say(
            "net {0}", ("−" if net < 0 else "+") + m(abs(net)))
    return kind, ""


def _ago(stamp: str) -> str:
    try:
        moment = datetime.datetime.fromisoformat(stamp)
    except ValueError:
        return ""
    seconds = (datetime.datetime.now() - moment).total_seconds()
    if seconds < 60:
        return say("just now")
    if seconds < 3600:
        return say("{0} min ago", int(seconds // 60))
    if moment.date() == datetime.date.today():
        return moment.strftime("%H:%M")
    return short_date(moment.date().isoformat())


class NotificationController(QObject):
    changed = Signal()
    openRequested = Signal(str)
    showWindowRequested = Signal()

    def __init__(self, tasks: BackgroundTaskManager, is_signed_in, parent=None):
        super().__init__(parent)
        self._tasks = tasks
        self._is_signed_in = is_signed_in
        self._items: list[dict] = []
        self._unread = 0
        self._tray = None
        self._busy = False
        self._again = False
        # Writes come in bursts; one check after the burst is enough.
        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(1500)
        self._debounce.timeout.connect(self.check)
        self._ticker = QTimer(self)
        self._ticker.setInterval(5 * 60_000)
        self._ticker.timeout.connect(self.check)
        self._ticker.start()

    # -- the tray ----------------------------------------------------------------
    def attach_tray(self, app, window, lock) -> None:
        """A tray icon, where the system has one: Windows notifications come
        from it, and with "keep running" the app lives on there."""
        try:
            from PySide6.QtGui import QAction, QIcon
            from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon
        except ImportError:
            return
        # A tray icon and its menu need the widgets application object.
        if not isinstance(app, QApplication) or not QSystemTrayIcon.isSystemTrayAvailable():
            return
        from utils.app_paths import resource_dir

        tray = QSystemTrayIcon(QIcon(os.path.join(resource_dir(), "assets", "icon.png")), app)
        tray.setToolTip("Helyosfer")
        menu = QMenu()
        for label, action in (
            (say("Open Helyosfer"), self.showWindowRequested.emit),
            (say("Lock"), lock),
            (say("Quit"), app.quit),
        ):
            entry = QAction(label, menu)
            entry.triggered.connect(action)
            menu.addAction(entry)
        tray.setContextMenu(menu)
        tray.activated.connect(lambda _reason: self.showWindowRequested.emit())
        tray.messageClicked.connect(self.showWindowRequested.emit)
        tray.show()
        self._tray = tray
        self.trayChanged.emit()
        self._menu = menu
        self.showWindowRequested.connect(lambda: _raise(window))

    trayChanged = Signal()

    @Property(bool, notify=trayChanged)
    def trayAvailable(self):
        return self._tray is not None

    # -- state -------------------------------------------------------------------
    @Property("QVariantList", notify=changed)
    def items(self):
        return self._items

    @Property(int, notify=changed)
    def unread(self):
        return self._unread

    @Slot()
    def soon(self):
        """Check shortly; called after every write."""
        self._debounce.start()

    @Slot()
    def check(self):
        if not self._is_signed_in():
            return
        if self._busy:
            self._again = True
            return
        self._busy = True

        def work(_cancel):
            from services import notification_service as engine

            fresh = engine.run_checks()
            return fresh, engine.recent(50), engine.unread_count()

        self._tasks.submit("notifications", work, on_success=self._arrived,
                           on_error=self._failed)

    def _failed(self, error) -> None:
        self._busy = False
        get_logger().warning("Bildirimler denetlenemedi: %s", type(error).__name__)

    def _arrived(self, result) -> None:
        self._busy = False
        fresh, recent, unread = result
        prefs = preferences.current()
        self._show(recent, unread)
        if fresh:
            if self._tray is not None and prefs.notify_desktop:
                for item in fresh[:3]:
                    title, body = describe(item, prefs.notify_amounts)
                    self._tray.showMessage(title, body or title)
            from services import notification_service as engine

            ids = [item["id"] for item in fresh]
            self._tasks.submit("notifications-delivered",
                               lambda _cancel: engine.mark_delivered(ids),
                               on_success=lambda _r: None, on_error=self._failed)
        if self._again:
            self._again = False
            self.check()

    def _show(self, recent, unread) -> None:
        views = []
        for item in recent:
            title, body = describe(item, True)
            views.append({
                "id": item["id"], "kind": item["kind"], "title": title, "body": body,
                "when": _ago(item["created_at"]), "read": item["read"],
                "section": item["section"],
                "tone": 1 if item["kind"] == "income" else (
                    -1 if item["kind"] in ("budget", "large_expense") else 0),
            })
        self._items = views
        self._unread = int(unread)
        self.changed.emit()

    @Slot()
    def markAllRead(self):
        from services import notification_service as engine

        self._tasks.submit("notifications-read", lambda _cancel: engine.mark_all_read(),
                           on_success=lambda _r: self.check(), on_error=self._failed)
        for item in self._items:
            item["read"] = True
        self._unread = 0
        self.changed.emit()

    @Slot()
    def clearAll(self):
        from services import notification_service as engine

        self._tasks.submit("notifications-clear", lambda _cancel: engine.clear(),
                           on_success=lambda _r: self.check(), on_error=self._failed)
        self._items, self._unread = [], 0
        self.changed.emit()

    @Slot(str)
    def open(self, section):
        if section:
            self.openRequested.emit(section)


def _raise(window) -> None:
    window.show()
    window.raise_()
    window.requestActivate()


# -- start with Windows -----------------------------------------------------------------
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def set_start_with_windows(enabled: bool) -> bool:
    """Adds or removes Helyosfer from the programs Windows starts at sign-in.

    Only the installed program (a frozen build) is registered; from source
    there is nothing stable to start. Returns whether it took effect.
    """
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return False
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0,
                        winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, "Helyosfer", 0, winreg.REG_SZ,
                              f'"{sys.executable}" --minimized')
        else:
            try:
                winreg.DeleteValue(key, "Helyosfer")
            except FileNotFoundError:
                pass
    return True
