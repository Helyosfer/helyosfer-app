"""Deposit interest, compound growth and time-to-goal calculations.

Pure functions: nothing here reads or writes the profile. Arithmetic is in
Decimal and only the outputs are rounded to the kurus.
"""

from __future__ import annotations

import math
from decimal import Decimal

from utils.financial_decimal import decimal_from, fiat

# Withholding on TL term deposits by term, as in force in 2026 (extended to
# 31.12.2026 by Presidential Decision 11444). The rate changes by decree, so
# the calculator lets the user type the current one; these are the defaults.
WITHHOLDING_BY_TERM = (
    (182, Decimal("0.175")),   # up to six months
    (365, Decimal("0.15")),    # up to one year
    (None, Decimal("0.10")),   # longer
)


def default_withholding_percent(days) -> float:
    """The withholding rate, in per cent, for a deposit of `days` days."""
    for limit, rate in WITHHOLDING_BY_TERM:
        if limit is None or int(days) <= limit:
            return float(rate * 100)
    return float(WITHHOLDING_BY_TERM[-1][1] * 100)
DAYS_IN_YEAR = Decimal(365)
MAX_YEARS = 100

DAILY, MONTHLY = "daily", "monthly"
_NOT_POSITIVE = "Lütfen 0'dan büyük değerler girin!"


def _positive(value) -> Decimal:
    try:
        number = decimal_from(value)
    except (TypeError, ValueError, ArithmeticError) as exc:
        raise ValueError(_NOT_POSITIVE) from exc
    if number <= 0:
        raise ValueError(_NOT_POSITIVE)
    return number


def deposit_interest(principal, annual_rate_percent, days,
                     withholding_percent=None) -> dict:
    """Simple interest on a term deposit, after withholding tax.

    gross = P * rate * days / 365; the tax is taken from the interest only.
    `withholding_percent` defaults to the rate for the term (it was a fixed
    5 %, which has not been the rate for years).
    """
    amount = _positive(principal)
    rate = _positive(annual_rate_percent) / 100
    term = int(days)
    if not 1 <= term <= 365 * MAX_YEARS:
        raise ValueError(_NOT_POSITIVE)
    if withholding_percent is None:
        withholding_percent = default_withholding_percent(term)
    withholding = decimal_from(withholding_percent) / 100
    if not 0 <= withholding < 1:
        raise ValueError("Stopaj oranı 0 ile 100 arasında olmalıdır.")
    gross = amount * rate * term / DAYS_IN_YEAR
    tax = gross * withholding
    net = gross - tax
    return {
        "withholding_percent": float(withholding * 100),
        "gross_interest": float(fiat(gross)),
        "tax": float(fiat(tax)),
        "net_interest": float(fiat(net)),
        "maturity_value": float(fiat(amount + net)),
    }


def compound_growth(principal, annual_rate_percent, years, monthly_deposit=0) -> dict:
    """Growth of a starting amount compounded yearly, with optional monthly
    contributions compounded monthly. Returns the year-end values as well.
    """
    amount = _positive(principal)
    rate = _positive(annual_rate_percent) / 100
    term = int(years)
    if not 1 <= term <= MAX_YEARS:
        raise ValueError("Süre 1 ile 100 yıl arasında olmalıdır.")
    try:
        deposit = decimal_from(monthly_deposit or 0)
    except (TypeError, ValueError, ArithmeticError) as exc:
        raise ValueError("Aylık katkı negatif olamaz.") from exc
    if deposit < 0:
        raise ValueError("Aylık katkı negatif olamaz.")

    # The monthly rate that compounds to the yearly one, so contributions
    # grow at the same return as the starting amount (rate / 12 compounded
    # monthly is a higher yearly return than `rate`).
    monthly_rate = Decimal(str((1 + float(rate)) ** (1 / 12) - 1))
    series = []
    for year in range(term + 1):
        value = amount * (1 + rate) ** year
        if deposit > 0:
            value += deposit * (((1 + monthly_rate) ** (year * 12) - 1) / monthly_rate)
        series.append(float(fiat(value)))
    invested = amount + deposit * term * 12
    final = Decimal(str(series[-1]))
    return {
        "invested": float(fiat(invested)),
        "final_value": float(final),
        "gain": float(final - fiat(invested)),
        "series": series,
    }


def time_to_goal(target, regular_deposit, period=MONTHLY, already_saved=0) -> dict:
    """How many regular deposits reach a target, and how long that takes."""
    wanted = _positive(target)
    deposit = _positive(regular_deposit)
    if period not in (DAILY, MONTHLY):
        raise ValueError("Dönem geçersiz.")
    try:
        saved = decimal_from(already_saved or 0)
    except (TypeError, ValueError, ArithmeticError) as exc:
        raise ValueError("Birikim tutarı negatif olamaz") from exc
    if saved < 0:
        raise ValueError("Birikim tutarı negatif olamaz")
    remaining = max(wanted - saved, Decimal(0))
    deposits = math.ceil(remaining / deposit)
    days = deposits if period == DAILY else deposits * 30
    return {
        "deposits": deposits,
        "period": period,
        "days": days,
        "remaining": float(fiat(remaining)),
    }
