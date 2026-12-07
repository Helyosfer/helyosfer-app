"""Controller for the portfolio: holdings, live prices, buying and selling.

Price lookups run in a separate process started by the asset service, so the
market-data libraries are never loaded into the interface process. Their
results arrive on a worker thread and are handed to the interface thread
through `run_on_main_thread`.
"""

from __future__ import annotations

from PySide6.QtCore import Property, Signal, Slot

from app.accounts import FormError, _Mutating, read_amount
from utils.formatters import parse_amount
from app.controllers import display_title, format_amount, short_date
from services.background_task_manager import BackgroundTaskManager
from app.language import later, percent, say, tr
from utils.logging_config import get_logger
from utils.ui_dispatch import run_on_main_thread

ASSET_TYPES = ("Hisse", "Altın", "Döviz", "Kripto", "Tahvil", "Diğer")
GOLD_KINDS = (
    ("GC=F", "Gram Altın", later("Gram gold")),
    ("GOLD-CEYREK", "Çeyrek Altın", later("Quarter gold coin")),
    ("GOLD-YARIM", "Yarım Altın", later("Half gold coin")),
    ("GOLD-TAM", "Tam Altın", later("Full gold coin")),
    ("GOLD-ONS", "Ons Altın", later("Ounce of gold")),
)
_GOLD_NAMES = {stored: label for _code, stored, label in GOLD_KINDS}


def gold_name(stored: str) -> str:
    """A gold holding's stored kind as shown; any other name is the user's own."""
    label = _GOLD_NAMES.get(stored)
    return say(label) if label else stored
_CODE_HINTS = {
    "Hisse": "THYAO", "Döviz": "USD", "Kripto": "BTC", "Tahvil": later("Symbol"), "Diğer": later("Symbol"),
}


def read_quantity(text: str) -> float:
    """'1.250,5', '1.000' or '0.00012' -> a positive float.

    The same rules as every amount field (`normalize_number_text`): "1.000"
    is a thousand here too, as it is in the unit price box beside it.
    """
    try:
        value = parse_amount(text, max_decimals=8)
    except ValueError:
        raise FormError(say("Enter a valid quantity, for example 2 or 0,5.")) from None
    if not 0 < value < 1e12:
        raise FormError(say("The quantity must be greater than 0."))
    return value


def format_unit_price(value: float) -> str:
    """A unit price with as many decimals as it needs: 1.234,50 or 0,00001234.

    Two decimals turned a coin worth 0,00001234 into "0,00", and the sell
    dialog was then filled in with that.
    """
    number = abs(float(value))
    if number == 0 or number >= 1:
        return format_amount(value)
    decimals = 2
    while decimals < 8 and round(number, decimals) == 0:
        decimals += 1
    decimals = min(8, decimals + 3)
    text = f"{number:.{decimals}f}".rstrip("0")
    if len(text.partition(".")[2]) < 2:
        text = f"{number:.2f}"
    from utils.formatters import current_decimal_separator

    return text.replace(".", current_decimal_separator())


def format_quantity(value: float) -> str:
    from utils.formatters import group_number

    return group_number(f"{value:,.8f}".rstrip("0").rstrip("."))


def format_signed_amount(value: float) -> str:
    return ("−" if value < 0 else "+") + format_amount(value) + " ₺"


class AssetsController(_Mutating):
    changed = Signal()
    pricingChanged = Signal()
    quoteChanged = Signal()

    def __init__(self, tasks: BackgroundTaskManager, parent=None):
        super().__init__(tasks, parent)
        self._holdings: list[dict] = []
        self._history: list[dict] = []
        self._totals = {"value": "—", "cost": "—", "pnl": "", "direction": 0}
        self._pricing = False
        self._unpriced = 0
        self._generation = 0
        self._quote = ""
        self._quote_busy = False
        self._quote_generation = 0
        self.dataChanged.connect(self.refresh)

    # -- state ---------------------------------------------------------------
    @Property("QVariantList", notify=changed)
    def holdings(self):
        return self._holdings

    @Property("QVariantList", notify=changed)
    def history(self):
        return self._history

    @Property(str, notify=changed)
    def valueText(self):
        return self._totals["value"]

    @Property(str, notify=changed)
    def costText(self):
        return self._totals["cost"]

    @Property(str, notify=changed)
    def pnlText(self):
        return self._totals["pnl"]

    @Property(int, notify=changed)
    def pnlDirection(self):
        return self._totals["direction"]

    @Property(int, notify=changed)
    def unpricedCount(self):
        """Holdings whose current price could not be fetched."""
        return self._unpriced

    @Property(bool, notify=pricingChanged)
    def pricing(self):
        return self._pricing

    @Property("QVariantList", constant=True)
    def types(self):
        return [{"key": key, "label": tr(key)} for key in ASSET_TYPES]

    @Property("QVariantList", constant=True)
    def goldKinds(self):
        return [{"key": code, "label": say(label)} for code, _stored, label in GOLD_KINDS]

    @Slot(str, result=str)
    def codeHint(self, asset_type):
        return say(_CODE_HINTS.get(asset_type, "Symbol"))

    @Property(str, notify=quoteChanged)
    def quote(self):
        """The last looked-up unit price as form text, or ''."""
        return self._quote

    @Property(bool, notify=quoteChanged)
    def quoteBusy(self):
        return self._quote_busy

    # -- loading -------------------------------------------------------------
    @Slot()
    def refresh(self):
        self._load(force=False)

    @Slot()
    def refreshPrices(self):
        self._load(force=True)

    def _load(self, force: bool) -> None:
        self._generation += 1
        generation = self._generation

        def fetch():
            from database.db import get_all_assets, get_asset_transaction_history
            from services.asset_service import cached_portfolio

            assets = get_all_assets()
            return assets, cached_portfolio(assets), get_asset_transaction_history(20)

        def loaded(data):
            if generation != self._generation:
                return
            assets, cached, history = data
            self._history = [self._history_row(item) for item in history]
            self._show(cached if cached else assets)
            if assets:
                self._price(assets, generation, force)

        def failed(error):
            get_logger().exception(
                "Varlıklar yüklenemedi.",
                exc_info=(type(error), error, error.__traceback__),
            )
            self._set_message(say("Your assets could not be loaded."))

        self._tasks.submit(
            "assets", lambda _cancel: fetch(),
            on_success=loaded, on_error=failed, replace=True,
        )

    def _price(self, assets: list[dict], generation: int, force: bool) -> None:
        from services.asset_service import fetch_portfolio_with_prices

        self._pricing = True
        self.pricingChanged.emit()

        def deliver(enriched, final):
            def apply():
                if generation != self._generation:
                    return
                if enriched:
                    self._show(enriched)
                if final:
                    self._pricing = False
                    self.pricingChanged.emit()
            run_on_main_thread(apply)

        fetch_portfolio_with_prices(
            assets,
            lambda enriched: deliver(enriched, True),
            cache_callback=lambda enriched: deliver(enriched, False),
            force_refresh=force,
        )

    def _show(self, assets: list[dict]) -> None:
        views = []
        value = cost = 0.0
        unpriced = 0
        for asset in assets:
            quantity = float(asset["quantity"])
            unit_cost = float(asset["purchase_price"])
            asset_cost = unit_cost * quantity
            price = asset.get("current_price")
            priced = price is not None
            asset_value = asset.get("total_value") if priced else None
            if asset_value is None and priced:
                asset_value = float(price) * quantity
            pnl = asset.get("pnl_amount") if priced else None
            if pnl is None and priced:
                pnl = asset_value - asset_cost
            pct = asset.get("pnl_pct") if priced else None
            cost += asset_cost
            if priced:
                value += asset_value
            else:
                value += asset_cost
                unpriced += 1
            views.append({
                "id": asset["id"],
                "assetType": asset["asset_type"],
                "name": gold_name(asset["asset_name"]),
                "code": asset["asset_code"],
                "kind": tr(asset["asset_type"]),
                "quantityText": format_quantity(quantity),
                "quantity": quantity,
                "costText": f"{format_unit_price(unit_cost)} ₺",
                "priceText": f"{format_unit_price(price)} ₺" if priced else "—",
                "priceForm": format_unit_price(price) if priced else "",
                "stale": bool(asset.get("stale")),
                "pricedAt": int(asset.get("priced_at") or 0),
                "valueText": f"{format_amount(asset_value)} ₺" if priced else "—",
                "pnlText": (
                    format_signed_amount(pnl)
                    + ("  ·  " + percent(pct, 1, signed=True)
                       if pct is not None else "")
                ) if priced else say("No price"),
                "direction": ((pnl > 0) - (pnl < 0)) if priced else 0,
                "priced": priced,
            })
        total_pnl = value - cost
        self._holdings = views
        self._groups = self._group(views, assets)
        self._unpriced = unpriced
        self._extras = self._extra_views(assets, value, cost)
        self._totals = {
            "value": f"{format_amount(value)} ₺",
            "cost": f"{format_amount(cost)} ₺",
            "pnl": (
                format_signed_amount(total_pnl)
                + ("  ·  " + percent(total_pnl / cost * 100, 1, signed=True) if cost else "")
            ) if views else "",
            "direction": (total_pnl > 0) - (total_pnl < 0),
        }
        self.changed.emit()

    @staticmethod
    def _group(views, assets) -> list[dict]:
        """One row per symbol: total quantity, weighted average cost, P&L."""
        groups: dict = {}
        for asset in assets:
            key = (asset["asset_type"], asset["asset_code"])
            quantity = float(asset["quantity"])
            entry = groups.setdefault(key, {
                "name": gold_name(asset["asset_name"]), "code": asset["asset_code"],
                "kind": tr(asset["asset_type"]), "quantity": 0.0, "cost": 0.0,
                "value": 0.0, "priced": True, "lots": 0,
            })
            entry["lots"] += 1
            entry["quantity"] += quantity
            entry["cost"] += float(asset["purchase_price"]) * quantity
            price = asset.get("current_price")
            if price is None:
                entry["priced"] = False
            else:
                entry["value"] += float(price) * quantity
        rows = []
        for entry in groups.values():
            average = entry["cost"] / entry["quantity"] if entry["quantity"] else 0.0
            pnl = entry["value"] - entry["cost"]
            rows.append({
                "name": entry["name"], "code": entry["code"], "kind": entry["kind"],
                "lots": entry["lots"],
                "quantityText": format_quantity(entry["quantity"]),
                "averageText": f"{format_unit_price(average)} ₺",
                "valueText": f"{format_amount(entry['value'])} ₺" if entry["priced"] else "—",
                "pnlText": (format_signed_amount(pnl) + "  ·  " + percent(
                    pnl / entry["cost"] * 100 if entry["cost"] else 0, 1, signed=True))
                if entry["priced"] else say("No price"),
                "direction": ((pnl > 0) - (pnl < 0)) if entry["priced"] else 0,
            })
        rows.sort(key=lambda row: row["name"].casefold())
        return rows

    @staticmethod
    def _extra_views(assets, value, cost) -> dict:
        """As-of time, dollar view, real (inflation-adjusted) view, alerts."""
        import datetime
        import time as _time

        from utils import preferences

        stamps = [int(a.get("priced_at") or 0) for a in assets if a.get("current_price") is not None]
        stale = any(a.get("stale") for a in assets if a.get("current_price") is not None)
        as_of = ""
        if stamps:
            moment = datetime.datetime.fromtimestamp(max(stamps))
            day = "" if moment.date() == datetime.date.today() else short_date(moment.date().isoformat()) + " "
            as_of = say("Prices as of {0}", f"{day}{moment:%H:%M}")
            if stale or _time.time() - max(stamps) > 3600:
                as_of += "  ·  " + say("last known prices")
        usd_cost = sum(a.get("cost_usd") or 0 for a in assets)
        usd_value = sum(a.get("value_usd") or 0 for a in assets)
        usd_text = ""
        if usd_cost > 0 and all(a.get("cost_usd") for a in assets if a.get("current_price") is not None):
            change = usd_value - usd_cost
            usd_text = say("In dollars: {0} $ cost, {1} $ now ({2})",
                           format_amount(usd_cost), format_amount(usd_value),
                           ("+" if change >= 0 else "−") + format_amount(abs(change)) + " $")
        real_text = ""
        inflation = preferences.current().inflation_percent
        if inflation > 0 and cost > 0:
            today = datetime.date.today()
            needed = 0.0
            for asset in assets:
                try:
                    bought = datetime.date.fromisoformat(str(asset.get("purchase_date") or "")[:10])
                except ValueError:
                    bought = today
                years = max(0.0, (today - bought).days / 365.25)
                needed += float(asset["purchase_price"]) * float(asset["quantity"]) * (
                    1 + inflation / 100) ** years
            real = value - needed
            real_text = say("After {0} % yearly inflation: {1}",
                            f"{inflation:g}".replace(".", ","), format_signed_amount(real))
        alerts = []
        try:
            from services.price_alert_service import triggered

            for hit in triggered(assets):
                if "above" in hit:
                    alerts.append(say("{0} is at {1} ₺, above your target of {2} ₺",
                                      hit["code"], format_unit_price(hit["price"]),
                                      format_unit_price(hit["above"])))
                else:
                    alerts.append(say("{0} is at {1} ₺, below your limit of {2} ₺",
                                      hit["code"], format_unit_price(hit["price"]),
                                      format_unit_price(hit["below"])))
        except (OSError, ValueError) as error:
            get_logger().warning("Fiyat alarmları okunamadı: %s", type(error).__name__)
        return {"asOf": as_of, "usd": usd_text, "real": real_text, "alerts": alerts}

    @Property("QVariantList", notify=changed)
    def groups(self):
        return getattr(self, "_groups", [])

    @Property("QVariantMap", notify=changed)
    def extras(self):
        return getattr(self, "_extras", {"asOf": "", "usd": "", "real": "", "alerts": []})

    @Slot(str, str, str, str)
    def setAlert(self, code, asset_type, above_text, below_text):
        from services.price_alert_service import set_alert

        def work():
            above = read_amount(above_text, say("upper target"), optional=True, decimals=8)
            below = read_amount(below_text, say("lower target"), optional=True, decimals=8)
            set_alert(code, asset_type, above or None, below or None)

        self._mutate(work)

    @Slot(str, str, result="QVariantMap")
    def alertFor(self, code, asset_type):
        from services.price_alert_service import alerts

        try:
            rule = alerts().get(((code or "").upper(), asset_type), {})
        except OSError:
            rule = {}
        return {
            "above": format_unit_price(rule["above"]) if rule.get("above") else "",
            "below": format_unit_price(rule["below"]) if rule.get("below") else "",
        }

    @staticmethod
    def _history_row(item: dict) -> dict:
        income = item["type"] == "income"
        return {
            "date": short_date(item["date"]) if item["date"] else "",
            "title": display_title(item["description"] or item["category"]),
            "kind": tr(item["category"]),
            "amount": ("+" if income else "−") + format_amount(item["amount"]) + " ₺",
            "income": income,
        }

    # -- quote ---------------------------------------------------------------
    @Slot(str, str)
    def lookUp(self, asset_type, code):
        """Fetches the current unit price for the add dialog."""
        from services.asset_service import fetch_portfolio_with_prices

        code = (code or "").strip().upper()
        if not code:
            self._set_message(say("Enter a symbol first."))
            return
        self._quote_generation += 1
        generation = self._quote_generation
        self._quote, self._quote_busy = "", True
        self.quoteChanged.emit()
        self._set_message("")

        def deliver(enriched):
            def apply():
                if generation != self._quote_generation:
                    return
                price = enriched[0].get("current_price") if enriched else None
                self._quote_busy = False
                self._quote = format_unit_price(price) if price else ""
                self.quoteChanged.emit()
                if not price:
                    self._set_message(
                        say("No price was found for this symbol. You can still enter one yourself.")
                    )
            run_on_main_thread(apply)

        probe = [{
            "id": 0, "asset_name": code, "asset_code": code, "asset_type": asset_type,
            "purchase_price": 1.0, "quantity": 1.0,
        }]
        fetch_portfolio_with_prices(probe, deliver, force_refresh=True)

    @Slot()
    def clearQuote(self):
        self._quote_generation += 1
        self._quote, self._quote_busy = "", False
        self.quoteChanged.emit()

    # -- actions -------------------------------------------------------------
    @Slot(str, str, str, str, str, int, bool)
    def buy(self, asset_type, code, name, quantity_text, price_text, account_id, deduct):
        self.buyWithFee(asset_type, code, name, quantity_text, price_text,
                        account_id, deduct, "")

    @Slot(str, str, str, str, str, int, bool, str)
    def buyWithFee(self, asset_type, code, name, quantity_text, price_text,
                   account_id, deduct, fee_text):
        def work():
            from services.asset_purchase_service import AssetPurchaseService

            symbol = (code or "").strip().upper()
            if asset_type not in ASSET_TYPES:
                raise FormError(say("Choose the kind of asset."))
            if not symbol:
                raise FormError(say("Enter the symbol."))
            label = (name or "").strip()
            if asset_type == "Altın":
                label = next(
                    (stored for gold, stored, _label in GOLD_KINDS if gold == symbol), label
                )
            if deduct and account_id < 0:
                raise FormError(say("Choose the account to pay from."))
            AssetPurchaseService.create_purchase(
                asset_name=label or symbol,
                asset_code=symbol,
                asset_type=asset_type,
                purchase_price=read_amount(price_text, say("unit price"), decimals=8),
                quantity=read_quantity(quantity_text),
                account_id=account_id if deduct else None,
                deduct_from_balance=deduct,
                fee=read_amount(fee_text, say("commission"), optional=True),
            )

        self._mutate(work)

    @Slot(int, str, str, int)
    def sell(self, asset_id, quantity_text, price_text, account_id):
        self.sellWithFee(asset_id, quantity_text, price_text, account_id, "")

    @Slot(int, str, str, int, str)
    def sellWithFee(self, asset_id, quantity_text, price_text, account_id, fee_text):
        def work():
            from services.asset_sale_service import AssetSaleService

            if account_id < 0:
                raise FormError(say("Choose the account that receives the money."))
            quantity = read_quantity(quantity_text) if (quantity_text or "").strip() else None
            AssetSaleService.sell(
                asset_id, read_amount(price_text, say("unit price"), decimals=8), account_id,
                quantity=quantity,
                fee=read_amount(fee_text, say("commission"), optional=True),
            )

        self._mutate(work)
