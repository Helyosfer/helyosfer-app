"""Locks Helyosfer by itself: after a quiet spell, when minimized, or when
Windows locks the session (Settings > Security).

Before this, an unlocked Helyosfer stayed on the overview for as long as the
computer was on; the app password only helped if the user remembered to
press Lock.
"""

from __future__ import annotations

import sys
import time

from PySide6.QtCore import QAbstractNativeEventFilter, QEvent, QObject, QTimer

from utils import preferences

# Input that counts as the user being there.
_ACTIVITY = frozenset((
    QEvent.Type.KeyPress, QEvent.Type.MouseButtonPress,
    QEvent.Type.MouseMove, QEvent.Type.Wheel, QEvent.Type.TouchBegin,
))

_WM_WTSSESSION_CHANGE = 0x02B1
_WTS_SESSION_LOCK = 0x7
_NOTIFY_FOR_THIS_SESSION = 0


def should_lock(idle_seconds: float, minutes: int) -> bool:
    """True once the user has been away for the chosen number of minutes."""
    return minutes > 0 and idle_seconds >= minutes * 60


class IdleLock(QObject):
    """Watches input to the application and calls `lock` when it is time."""

    def __init__(self, qt_app, is_signed_in, lock, *, clock=time.monotonic,
                 parent=None):
        super().__init__(parent)
        self._is_signed_in = is_signed_in
        self._lock = lock
        self._clock = clock
        self._last_input = clock()
        self._windows_hook = None
        qt_app.installEventFilter(self)
        self._timer = QTimer(self)
        self._timer.setInterval(15_000)
        self._timer.timeout.connect(self.check)
        self._timer.start()

    def eventFilter(self, watched, event):  # noqa: N802 - Qt's name
        if event.type() in _ACTIVITY:
            self._last_input = self._clock()
        return False

    def check(self) -> None:
        if not self._is_signed_in():
            self._last_input = self._clock()
            return
        minutes = preferences.current().auto_lock_minutes
        if should_lock(self._clock() - self._last_input, minutes):
            self._lock()
            self._last_input = self._clock()

    # -- the window ---------------------------------------------------------------
    def watch_window(self, window) -> None:
        window.visibilityChanged.connect(self._visibility_changed)
        if sys.platform == "win32":
            self._windows_hook = _SessionLockFilter(self._session_locked)
            self._windows_hook.register(window)

    def _visibility_changed(self, visibility) -> None:
        from PySide6.QtGui import QWindow

        if (visibility == QWindow.Visibility.Minimized
                and preferences.current().lock_on_minimize
                and self._is_signed_in()):
            self._lock()

    def _session_locked(self) -> None:
        if preferences.current().lock_on_minimize and self._is_signed_in():
            self._lock()


class _SessionLockFilter(QAbstractNativeEventFilter):
    """Hears Windows say "this session was locked" (Win+L, screen lock)."""

    def __init__(self, on_lock):
        super().__init__()
        self._on_lock = on_lock

    def register(self, window) -> None:
        import ctypes
        from PySide6.QtCore import QCoreApplication

        try:
            ctypes.windll.wtsapi32.WTSRegisterSessionNotification(
                int(window.winId()), _NOTIFY_FOR_THIS_SESSION)
        except (AttributeError, OSError):
            return
        QCoreApplication.instance().installNativeEventFilter(self)

    def nativeEventFilter(self, event_type, message):  # noqa: N802 - Qt's name
        if event_type != b"windows_generic_MSG":
            return False, 0
        from ctypes import wintypes

        msg = wintypes.MSG.from_address(int(message))
        if (msg.message == _WM_WTSSESSION_CHANGE
                and msg.wParam == _WTS_SESSION_LOCK):
            self._on_lock()
        return False, 0

