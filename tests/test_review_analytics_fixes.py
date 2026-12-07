"""Regressions for the investment and analytics findings of the 0.2.0 review."""

import datetime
import os
import tempfile
import unittest
from unittest import mock


class CurrencyAndQuoteTest(unittest.TestCase):
    def test_pence_are_divided_into_pounds(self):
        from services.asset_service import major_currency

        self.assertEqual(major_currency("GBp"), ("GBP", 100.0))
        self.assertEqual(major_currency("ZAc"), ("ZAR", 100.0))
        self.assertEqual(major_currency("ILA"), ("ILS", 100.0))
        self.assertEqual(major_currency("usd"), ("USD", 1.0))

    def test_a_london_share_is_priced_in_pounds(self):
        from services import asset_service

        quote = mock.Mock()
        quote.history.return_value = __import__("pandas").DataFrame(
            {"Close": [250.0]})
        quote.fast_info = {"currency": "GBp"}
        with mock.patch("yfinance.Ticker", return_value=quote):
            self.assertEqual(
                asset_service._quote_in_its_currency("VOD.L"), (2.5, "GBP"))

    def test_crypto_pairs_are_converted_from_their_own_currency(self):
        from services import asset_service

        self.assertEqual(asset_service.crypto_quote_currency("BTC-EUR"), "EUR")
        self.assertEqual(asset_service.crypto_quote_currency("USDT-TRY"), "TRY")
        self.assertEqual(asset_service.crypto_quote_currency("ETH-USDT"), "USD")
        with mock.patch.object(asset_service, "_fetch_usdtry_rate",
                               return_value=40.0):
            self.assertEqual(
                asset_service._normalize_to_try(41.0, "Kripto", "USDT-TRY"),
                41.0)
            self.assertEqual(
                asset_service._normalize_to_try(2.0, "Kripto", "BTC-USD"), 80.0)

    def test_gold_coins_hold_twenty_two_carat_gold(self):
        from services.asset_service import GOLD_TYPE_MULTIPLIERS

        self.assertAlmostEqual(GOLD_TYPE_MULTIPLIERS["GOLD-CEYREK"], 1.604)
        self.assertAlmostEqual(GOLD_TYPE_MULTIPLIERS["GOLD-TAM"], 6.416)


class LastGoodPriceTest(unittest.TestCase):
    def test_a_failed_lookup_keeps_the_last_good_price(self):
        from services.asset_service import _fill_from_stale

        stale = [{"id": 1, "current_price": 120.0, "quantity": 1}]
        fresh = [{"id": 1, "current_price": None, "quantity": 1},
                 {"id": 2, "current_price": None}]
        filled = _fill_from_stale(fresh, stale)
        self.assertEqual(filled[0]["current_price"], 120.0)
        self.assertTrue(filled[0]["stale"])
        self.assertIsNone(filled[1]["current_price"])

    def test_a_failure_is_never_stored_over_a_price(self):
        from services import asset_service

        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        with mock.patch("database.db.DB_NAME",
                        os.path.join(folder.name, "finance.db")):
            from database.init_db import initialize_database

            initialize_database()
            asset = {"id": 7, "quantity": 2.0, "purchase_price": 10.0}
            asset_service._store_cached_portfolio(
                [dict(asset, current_price=15.0)])
            asset_service._store_cached_portfolio(
                [dict(asset, current_price=None)])
            cached = asset_service.cached_portfolio([asset])
        self.assertEqual(cached[0]["current_price"], 15.0)


class HealthScoreTest(unittest.TestCase):
    def test_spending_with_no_income_is_not_good(self):
        from services.insights_service import (
            _score_debt_ratio, _score_savings_rate,
        )

        self.assertEqual(_score_savings_rate(0, 90000)[0], 0.0)
        self.assertEqual(_score_debt_ratio(50000, 0)[0], 0.0)
        self.assertEqual(_score_debt_ratio(0, 0)[0], 100.0)

    def test_steady_daily_spending_is_not_volatile(self):
        from services.insights_service import (
            _monthly_expense_series, _score_volatility,
        )

        today = datetime.date(2026, 12, 7)
        records = [
            {"date": datetime.datetime.combine(
                today - datetime.timedelta(days=offset), datetime.time(12)),
             "amount": 1000.0}
            for offset in range(90)
        ]
        series = _monthly_expense_series(records, today=today)
        self.assertEqual(_score_volatility(series)[0], 100.0)


class FormattingTest(unittest.TestCase):
    def test_small_unit_prices_keep_their_digits(self):
        from app.assets import format_unit_price

        self.assertEqual(format_unit_price(0.00001234), "0,00001234")
        self.assertEqual(format_unit_price(1234.5), "1.234,50")


class BudgetSuggestionTest(unittest.TestCase):
    def test_a_category_with_gaps_does_not_raise(self):
        from decimal import Decimal

        from services import budget_service

        totals = [{"Market": Decimal("100")}, {}, {"Market": Decimal("50")}]
        with mock.patch.object(budget_service, "_actual_category_totals",
                               side_effect=totals):
            self.assertEqual(
                budget_service.suggest_category_budget("Market", 3),
                Decimal("50.00"))


if __name__ == "__main__":
    unittest.main()
