"""A card's statement, due day and minimum payment; and the reminders."""

import datetime
import os
import tempfile
import unittest
from unittest import mock

from tests.fixtures import AccountFixtureMixin
from utils import preferences


class CardStatementTest(AccountFixtureMixin, unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        patch = mock.patch("database.db.DB_NAME",
                           os.path.join(self._tmp.name, "finance.db"))
        patch.start()
        self.addCleanup(patch.stop)
        from database.init_db import initialize_database

        initialize_database()
        self.addCleanup(preferences.apply, preferences.Preferences())

    def test_dates_and_the_minimum(self):
        from services.card_service import (
            due_date, last_statement_day, minimum_payment,
        )

        today = datetime.date(2026, 12, 7)
        self.assertEqual(last_statement_day(4, today), datetime.date(2026, 12, 4))
        self.assertEqual(last_statement_day(20, today), datetime.date(2026, 11, 20))
        self.assertEqual(last_statement_day(31, datetime.date(2026, 3, 1)),
                         datetime.date(2026, 2, 28))
        self.assertEqual(due_date(datetime.date(2026, 12, 4), None),
                         datetime.date(2026, 12, 14))
        self.assertEqual(due_date(datetime.date(2026, 12, 20), 5),
                         datetime.date(2027, 1, 5))
        self.assertEqual(minimum_payment(10000, 40000), 2000.0)
        self.assertEqual(minimum_payment(10000, 60000), 4000.0)

    def test_what_is_left_after_a_payment_since_the_statement(self):
        from services.account_service import AccountService
        from services.card_service import card_statement
        from services.transaction_service import TransactionService

        today = datetime.date.today()
        statement_day = (today - datetime.timedelta(days=3)).day
        bank = self.create_test_account("Banka", 20000.0)
        card = AccountService.create_account(
            "Kart", "credit_card", 0, credit_limit=30000,
            statement_date=statement_day)
        before = (today - datetime.timedelta(days=10)).isoformat()
        TransactionService.add_transaction(
            card, 3000.0, "expense", "Süpermarket", "x",
            transaction_date=f"{before} 10:00:00", detect_subscription=False)
        TransactionService.add_transaction(
            card, 500.0, "expense", "Süpermarket", "after statement",
            detect_subscription=False)
        AccountService.pay_credit_card_debt(card, bank, 1000.0)
        statement = card_statement(AccountService.get_account(card), today)
        self.assertEqual(statement["statement_debt"], 3000.0)
        self.assertEqual(statement["paid"], 1000.0)
        self.assertEqual(statement["left_to_pay"], 2000.0)
        self.assertEqual(statement["minimum"], 600.0)
        self.assertEqual(statement["minimum_left"], 0.0)

    def test_reminders_list_hand_payments_and_respect_the_switch(self):
        from database.db import insert_recurring_payment
        from services.reminder_service import collect_reminders

        account = self.create_test_account("Banka", 20000.0)
        soon = (datetime.date.today() + datetime.timedelta(days=2)).isoformat()
        insert_recurring_payment("Kira", 15000.0, "Ev Kirası", "monthly", soon,
                                 False, account_id=account)
        insert_recurring_payment("Netflix", 150.0, "Dijital Abonelik", "monthly",
                                 soon, True, account_id=account)
        names = [item["name"] for item in collect_reminders()]
        self.assertEqual(names, ["Kira"])
        preferences.apply(preferences.Preferences(reminders=False))
        self.assertEqual(collect_reminders(), [])


if __name__ == "__main__":
    unittest.main()
