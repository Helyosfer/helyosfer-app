"""Helyosfer locks by itself after the quiet spell the user chose."""

import unittest

try:
    from PySide6.QtGui import QGuiApplication

    from app.idle import IdleLock, should_lock
except ImportError:  # pragma: no cover - the interface toolkit is optional
    IdleLock = None

from utils import preferences


@unittest.skipIf(IdleLock is None, "PySide6 is not installed")
class IdleLockTest(unittest.TestCase):
    def setUp(self):
        self.qt = QGuiApplication.instance() or QGuiApplication([])
        self.now = 1000.0
        self.locked = 0
        self.signed_in = True
        self.addCleanup(preferences.apply, preferences.Preferences())

    def _lock(self):
        self.locked += 1

    def _make(self):
        return IdleLock(self.qt, lambda: self.signed_in, self._lock,
                        clock=lambda: self.now)

    def test_the_rule(self):
        self.assertFalse(should_lock(10_000, 0))
        self.assertFalse(should_lock(299, 5))
        self.assertTrue(should_lock(300, 5))

    def test_it_locks_after_the_chosen_minutes_and_only_once(self):
        preferences.apply(preferences.Preferences(auto_lock_minutes=5))
        idle = self._make()
        self.now += 299
        idle.check()
        self.assertEqual(self.locked, 0)
        self.now += 2
        idle.check()
        self.assertEqual(self.locked, 1)
        idle.check()
        self.assertEqual(self.locked, 1)

    def test_never_means_never(self):
        idle = self._make()
        self.now += 10 ** 6
        idle.check()
        self.assertEqual(self.locked, 0)

    def test_the_clock_starts_again_at_sign_in(self):
        preferences.apply(preferences.Preferences(auto_lock_minutes=1))
        idle = self._make()
        self.signed_in = False
        self.now += 600
        idle.check()
        self.signed_in = True
        self.now += 30
        idle.check()
        self.assertEqual(self.locked, 0)


if __name__ == "__main__":
    unittest.main()
