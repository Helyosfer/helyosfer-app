"""The user's preferences are checked, kept and applied everywhere."""

import datetime
import os
import tempfile
import unittest

from utils import preferences
from utils.config_store import ConfigStore


class PreferencesTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        self.store = ConfigStore(os.path.join(self._tmp.name, "config.json"))
        self.addCleanup(preferences.apply, preferences.Preferences())

    def test_a_damaged_value_falls_back_to_its_default_alone(self):
        self.store.put("preferences", payday=99, text_scale=1.3,
                       number_format="xx", dashboard_cards=["recent", "nope"])
        loaded = preferences.load(self.store)
        self.assertEqual(loaded.payday, 1)
        self.assertEqual(loaded.text_scale, 1.3)
        self.assertEqual(loaded.number_format, "tr")
        self.assertEqual(loaded.dashboard_cards, ["recent"])

    def test_a_bad_change_is_refused_and_nothing_is_saved(self):
        preferences.load(self.store)
        with self.assertRaises(ValueError):
            preferences.update(self.store, payday=31)
        self.assertEqual(self.store.get("preferences"), {})

    def test_the_english_number_format_reads_and_writes_amounts(self):
        from utils.formatters import format_amount_value, parse_amount

        preferences.update(self.store, number_format="en")
        self.assertEqual(format_amount_value(1234.5), "1,234.50")
        self.assertEqual(parse_amount("1,234.50"), 1234.5)
        self.assertEqual(parse_amount("12.5"), 12.5)
        self.assertEqual(parse_amount("1,000"), 1000.0)
        preferences.update(self.store, number_format="tr")
        self.assertEqual(format_amount_value(1234.5), "1.234,50")
        self.assertEqual(parse_amount("1,5"), 1.5)

    def test_gold_coin_grams_reach_the_portfolio(self):
        from services.asset_service import GOLD_TYPE_MULTIPLIERS

        preferences.update(self.store, gold_multipliers={"GOLD-CEYREK": 1.65})
        self.assertEqual(GOLD_TYPE_MULTIPLIERS["GOLD-CEYREK"], 1.65)
        self.assertEqual(GOLD_TYPE_MULTIPLIERS["GOLD-TAM"], 6.416)


class PaydayTest(unittest.TestCase):
    def test_the_month_runs_from_pay_day_to_pay_day(self):
        from services.payday_service import last_payday, next_payday

        day = datetime.date(2026, 12, 7)
        self.assertEqual(last_payday(day, 15), datetime.date(2026, 11, 15))
        self.assertEqual(next_payday(day, 15), datetime.date(2026, 12, 15))
        self.assertEqual(next_payday(datetime.date(2026, 12, 20), 15),
                         datetime.date(2027, 1, 15))
        self.assertEqual(last_payday(datetime.date(2026, 1, 3), 28),
                         datetime.date(2025, 12, 28))

    def test_the_overview_month_follows_the_pay_day(self):
        from services.dashboard_period_service import period_bounds

        day = datetime.date(2026, 12, 7)
        self.assertEqual(period_bounds("1 Ay", day, payday=15)[0],
                         datetime.date(2026, 11, 15))
        self.assertEqual(period_bounds("1 Ay", day, payday=1)[0],
                         datetime.date(2026, 11, 8))



class InsightExclusionTest(unittest.TestCase):
    def setUp(self):
        from unittest import mock

        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        patch = mock.patch("database.db.DB_NAME",
                           os.path.join(self._tmp.name, "finance.db"))
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(preferences.apply, preferences.Preferences())
        from database.init_db import initialize_database
        from services.account_service import AccountService
        from services.transaction_service import TransactionService

        initialize_database()
        account = AccountService.create_account("Banka", "checking", 1000.0)
        for category in ("Süpermarket", "Tatil/Konaklama"):
            TransactionService.add_transaction(
                account, 100.0, "expense", category, "x",
                detect_subscription=False)

    def test_a_category_left_out_of_insights_is_not_counted(self):
        from services.insights_service import _load_transactions

        self.assertEqual(len(_load_transactions(30, ("expense",))), 2)
        preferences.apply(preferences.Preferences(
            insight_excluded_categories=["Tatil/Konaklama"]))
        records = _load_transactions(30, ("expense",))
        self.assertEqual([r["category"] for r in records], ["Süpermarket"])

    def test_a_yearly_return_grows_the_balance(self):
        from services.projection_service import simulate_scenario

        daily = (1.10) ** (1 / 365) - 1
        result = simulate_scenario(1000, 0, 0, days=365, r=daily)
        self.assertAlmostEqual(result["base_final"], 1100, delta=1)
        flat = simulate_scenario(1000, 0, 0, days=365)
        self.assertEqual(flat["base_final"], 1000)


if __name__ == "__main__":
    unittest.main()
