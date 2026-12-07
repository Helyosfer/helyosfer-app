"""Commission, target prices and the dollar rate for holdings."""

import os
import tempfile
import unittest
from unittest import mock

from tests.fixtures import AccountFixtureMixin


class InvestmentFeaturesTest(AccountFixtureMixin, unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        patch = mock.patch("database.db.DB_NAME",
                           os.path.join(self._tmp.name, "finance.db"))
        patch.start()
        self.addCleanup(patch.stop)
        from database.init_db import initialize_database

        initialize_database()
        self.bank = self.create_test_account("Banka", 10000.0)

    def _balance(self):
        from services.account_service import AccountService

        return AccountService.get_account(self.bank)["balance"]

    def test_a_commission_is_part_of_cost_and_comes_off_a_sale(self):
        from database.db import get_all_assets
        from services.asset_purchase_service import AssetPurchaseService
        from services.asset_sale_service import AssetSaleService

        AssetPurchaseService.create_purchase(
            asset_name="THYAO", asset_code="THYAO", asset_type="Hisse",
            purchase_price=100, quantity=10, account_id=self.bank, fee=20)
        self.assertEqual(self._balance(), 10000.0 - 1020.0)
        holding = get_all_assets()[0]
        self.assertAlmostEqual(holding["purchase_price"], 102.0)
        proceeds = AssetSaleService.sell(holding["id"], 110, self.bank, fee=15)
        self.assertEqual(proceeds, 1085.0)
        self.assertEqual(self._balance(), 10000.0 - 1020.0 + 1085.0)

    def test_a_commission_larger_than_the_sale_is_refused(self):
        from database.db import get_all_assets
        from services.asset_purchase_service import AssetPurchaseService
        from services.asset_sale_service import AssetSaleService

        AssetPurchaseService.create_purchase(
            asset_name="X", asset_code="X", asset_type="Hisse",
            purchase_price=1, quantity=1, deduct_from_balance=False)
        with self.assertRaises(ValueError):
            AssetSaleService.sell(get_all_assets()[0]["id"], 1, self.bank, fee=5)
        self.assertEqual(len(get_all_assets()), 1)

    def test_target_prices(self):
        from services.price_alert_service import alerts, set_alert, triggered

        set_alert("thyao", "Hisse", above=300)
        set_alert("BTC", "Kripto", below=50)
        with self.assertRaises(ValueError):
            set_alert("X", "Hisse", above=10, below=20)
        entries = [
            {"asset_code": "THYAO", "asset_type": "Hisse", "current_price": 310.0},
            {"asset_code": "THYAO", "asset_type": "Hisse", "current_price": 310.0},
            {"asset_code": "BTC", "asset_type": "Kripto", "current_price": 60.0},
        ]
        hits = triggered(entries)
        self.assertEqual([(hit["code"], hit.get("above")) for hit in hits],
                         [("THYAO", 300.0)])
        set_alert("THYAO", "Hisse")
        self.assertNotIn(("THYAO", "Hisse"), alerts())

    def test_the_rate_on_a_day_is_the_last_one_known(self):
        from services.asset_service import _rate_on

        history = {"2026-06-01": 38.0, "2026-06-03": 38.5}
        self.assertEqual(_rate_on(history, "2026-06-02 10:00:00"), 38.0)
        self.assertEqual(_rate_on(history, "2026-07-01"), 38.5)
        self.assertEqual(_rate_on(history, "2026-01-01"), 38.0)
        self.assertIsNone(_rate_on({}, "2026-01-01"))


if __name__ == "__main__":
    unittest.main()
