"""Target prices for a holding: tell me when it goes above or below.

Kept per symbol (and kind), so every lot of the same share shares them. A
symbol is not financial data; the thresholds are prices, not amounts held.
"""

from __future__ import annotations

from database.db import managed_connection


def _ensure(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS price_alerts ("
        " asset_code TEXT NOT NULL, asset_type TEXT NOT NULL,"
        " above REAL, below REAL, PRIMARY KEY (asset_code, asset_type))"
    )


def _clean(value):
    if value is None:
        return None
    value = float(value)
    if value <= 0:
        raise ValueError("Hedef fiyat sıfırdan büyük olmalıdır.")
    return value


def set_alert(code: str, asset_type: str, above=None, below=None) -> None:
    """Sets (or, with both empty, removes) the alert for a symbol."""
    above, below = _clean(above), _clean(below)
    if above is not None and below is not None and below >= above:
        raise ValueError("Alt sınır üst sınırdan küçük olmalıdır.")
    code = str(code or "").strip().upper()
    with managed_connection() as conn:
        _ensure(conn)
        if above is None and below is None:
            conn.execute(
                "DELETE FROM price_alerts WHERE asset_code = ? AND asset_type = ?",
                (code, asset_type))
        else:
            conn.execute(
                "INSERT OR REPLACE INTO price_alerts VALUES (?, ?, ?, ?)",
                (code, asset_type, above, below))
        conn.commit()


def alerts() -> dict:
    """{(code, type): {"above": float|None, "below": float|None}}"""
    with managed_connection() as conn:
        _ensure(conn)
        rows = conn.execute(
            "SELECT asset_code, asset_type, above, below FROM price_alerts"
        ).fetchall()
    return {(r[0], r[1]): {"above": r[2], "below": r[3]} for r in rows}


def triggered(entries, known=None) -> list[dict]:
    """[{code, type, price, above|below}] for priced holdings past a target.

    `entries` are portfolio entries with `asset_code`, `asset_type` and
    `current_price`; each symbol is reported once.
    """
    known = alerts() if known is None else known
    seen = set()
    found = []
    for entry in entries:
        key = (str(entry.get("asset_code") or "").upper(), entry.get("asset_type"))
        price = entry.get("current_price")
        if key in seen or key not in known or price is None:
            continue
        seen.add(key)
        rule = known[key]
        if rule["above"] is not None and price >= rule["above"]:
            found.append({"code": key[0], "type": key[1], "price": price,
                          "above": rule["above"]})
        elif rule["below"] is not None and price <= rule["below"]:
            found.append({"code": key[0], "type": key[1], "price": price,
                          "below": rule["below"]})
    return found
