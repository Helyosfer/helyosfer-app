"""A debt paid off and a goal reached are celebrated; rows just added are marked."""

import os
import tempfile
import unittest
from unittest import mock

try:
    from PySide6.QtGui import QGuiApplication

    from app.payments import DebtsController
    from app.planning import SavingsController
except ImportError:  # pragma: no cover - the interface toolkit is optional
    DebtsController = None

from app.controllers import mark_fresh
from tests.fixtures import AccountFixtureMixin


class _NowTasks:
    """Runs submitted work at once, as the background manager would later."""

    def submit(self, name, work, on_success, on_error, **_options):
        try:
            result = work(None)
        except Exception as error:  # noqa: BLE001 - handed on, as the manager does
            on_error(error)
        else:
            on_success(result)


class MarkFreshTest(unittest.TestCase):
    def test_nothing_is_new_on_the_first_load(self):
        rows = [{"id": 1}, {"id": 2}]
        self.assertEqual(mark_fresh(rows, None), {1, 2})
        self.assertEqual([row["fresh"] for row in rows], [False, False])

    def test_only_the_added_row_is_new(self):
        rows = [{"id": 1}, {"id": 3}]
        mark_fresh(rows, {1, 2})
        self.assertEqual([row["fresh"] for row in rows], [False, True])


@unittest.skipIf(DebtsController is None, "PySide6 is not installed")
class MomentsTest(AccountFixtureMixin, unittest.TestCase):
    def setUp(self):
        self.qt = QGuiApplication.instance() or QGuiApplication([])
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        patch = mock.patch("database.db.DB_NAME",
                           os.path.join(self._tmp.name, "finance.db"))
        patch.start()
        self.addCleanup(patch.stop)
        from database.init_db import initialize_database

        initialize_database()
        self.bank = self.create_test_account("Banka", 100000.0)

    def _watch(self, controller):
        seen = {"moments": [], "saved": 0}
        controller.celebrated.connect(lambda kind, name: seen["moments"].append((kind, name)))
        controller.saved.connect(lambda: seen.__setitem__("saved", seen["saved"] + 1))
        return seen

    def test_a_new_debt_arrives_fresh_and_paying_it_off_is_celebrated(self):
        debts = DebtsController(_NowTasks())
        seen = self._watch(debts)
        debts.refresh()
        debts.addDebt("Araba kredisi", "1.000", "3", False, "", -1)
        self.assertTrue(debts.debts[0]["fresh"])
        debt_id = debts.debts[0]["id"]

        debts.pay(debt_id, self.bank, 1)
        self.assertEqual(seen["moments"], [])
        self.assertFalse(debts.debts[0]["fresh"])

        debts.pay(debt_id, self.bank, 0)
        self.assertEqual(seen["moments"], [("debt", "Araba kredisi")])
        self.assertEqual(debts.debts, [])
        # The celebration takes the place of the plain "Done".
        self.assertEqual(seen["saved"], 2)

    def test_reaching_a_goal_is_celebrated_once(self):
        savings = SavingsController(_NowTasks())
        seen = self._watch(savings)
        savings.refresh()
        savings.addGoal("Tatil", "2.000", "")
        goal = savings.goals[0]
        self.assertTrue(goal["fresh"])

        savings.move(goal["id"], goal["uid"], "500", self.bank, True)
        self.assertEqual(seen["moments"], [])
        savings.move(goal["id"], goal["uid"], "1.500", self.bank, True)
        self.assertEqual(seen["moments"], [("goal", "Tatil")])
        savings.refresh()
        self.assertEqual(len(seen["moments"]), 1)


if __name__ == "__main__":
    unittest.main()
