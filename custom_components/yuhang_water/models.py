"""Strict, privacy-preserving normalization of observed portal responses."""

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from urllib.parse import parse_qs, urlsplit

from .const import HOST


class WaterError(Exception):
    """An upstream failure; messages must never contain response bodies."""


class AuthError(WaterError):
    """The portal explicitly rejected the credential or account binding."""


def parse_link(value: str) -> str:
    """Accept only this portal's HTTPS link, never an arbitrary request target."""
    try:
        url = urlsplit(value.strip())
        query = parse_qs(url.query)
        if (
            url.scheme != "https"
            or url.hostname != HOST
            or url.port not in (None, 443)
            or url.username
            or url.password
            or query.get("companyid") != ["yuhang"]
        ):
            raise ValueError
        tokens = query.get("token", [])
        if len(tokens) != 1 or not re.fullmatch(r"[A-Za-z0-9_.~-]{8,2048}", tokens[0]):
            raise ValueError
        return tokens[0]
    except (ValueError, TypeError):
        raise ValueError("Invalid Yuhang authorization link") from None


def number(value, unit: str = "") -> float | None:
    """Parse observed unit-suffixed numbers without turning missing data into zero."""
    if value is None or isinstance(value, bool):
        return None
    text = str(value).strip()
    if unit and text.endswith(unit):
        text = text[: -len(unit)].strip()
    if not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", text):
        return None
    try:
        n = Decimal(text)
        return float(n) if n.is_finite() else None
    except InvalidOperation:
        return None


def day(value) -> date | None:
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def _bill_fields(row: dict) -> dict:
    """Use the same public fields for the latest bill and every historical bill."""
    period = row.get("zdyf")
    if not isinstance(period, str) or not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", period):
        period = None
    return {
        "bill_period": period,
        "bill_amount": number(row.get("hjje"), "元"),
        "bill_usage": number(row.get("ysl"), "吨"),
        "bill_paid": {"交清": True, "未交清": False, "未交": False}.get(str(row.get("xzbz"))),
        "reading_date": day(row.get("bccb")),
        "previous_reading_date": day(row.get("sccb")),
        "meter_reading": number(row.get("bqxz")),
    }


def _bill_history(bills: list) -> list[dict]:
    """One unambiguous statement per period. Never infer payment dates or daily usage."""
    rows, conflicts = {}, set()
    for raw in bills:
        row = _bill_fields(raw)
        period = row["bill_period"]
        if not period:
            continue
        if period in rows and rows[period] != row:
            conflicts.add(period)
        rows[period] = row
    return [
        rows[key]
        for key in sorted(rows.keys() - conflicts)
        if rows[key]["bill_amount"] is not None
        and rows[key]["bill_amount"] >= 0
        and (rows[key]["bill_usage"] is None or rows[key]["bill_usage"] >= 0)
    ]


def normalize(info: dict, bills: list, owed: list) -> dict:
    """Only export explicitly understood numeric/date fields, no customer identity."""
    if not isinstance(info, dict) or not isinstance(bills, list) or not isinstance(owed, list):
        raise WaterError("Unexpected data structure")
    if any(not isinstance(b, dict) for b in bills + owed):
        raise WaterError("Unexpected bill structure")
    if info.get("hh") is not None:
        bills = [b for b in bills if "hh" not in b or str(b["hh"]) == str(info["hh"])]
    # Select by actual reading date; the server's ordering is not a contract.
    dated = [b for b in bills if day(b.get("bccb")) is not None]
    latest = max(dated, key=lambda b: (day(b["bccb"]), str(b.get("zdyf", "")))) if dated else {}
    quantities = [number(info.get(k)) for k in ("jt1sl", "jt2sl", "jt3sl")]
    # An explicitly empty, successful arrears response proves zero debt.
    debt = number(info.get("qfje"), "元")
    if not owed:
        debt = 0.0
    elif debt is None:
        amounts = [number(b.get("hjje"), "元") for b in owed]
        if all(v is not None for v in amounts):
            debt = float(sum(Decimal(str(v)) for v in amounts))
    return {
        "balance": number(info.get("yskye"), "元"),
        "amount_due": debt,
        "unpaid_count": len(owed),
        "year_usage": sum(quantities) if all(v is not None for v in quantities) else None,
        **_bill_fields(latest),
        "bill_history": _bill_history(bills),
    }
