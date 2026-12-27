from datetime import date

import pytest
from yuhang_water.models import WaterError, normalize, number, parse_link


@pytest.mark.parametrize(
    "raw,unit,expected",
    [
        (None, "", None),
        ("", "", None),
        ("--", "", None),
        (True, "", None),
        ("NaN", "", None),
        ("21吨", "吨", 21),
        ("59.85元", "元", 59.85),
        ("0元", "元", 0),
        ("21吨", "元", None),
        ("12abc", "", None),
    ],
)
def test_numbers(raw, unit, expected):
    assert number(raw, unit) == expected


def test_period_is_not_month_and_uses_latest_reading():
    bills = [
        {"bccb": "2026-01-02", "bqxz": 120, "ysl": "10吨"},
        {
            "zdyf": "2026-03",
            "sccb": "2026-01-02",
            "bccb": "2026-03-02",
            "bqxz": 135,
            "ysl": "15吨",
            "hjje": "42.75元",
            "xzbz": "交清",
        },
    ]
    d = normalize({"yskye": "0", "qfje": None, "jt1sl": 25, "jt2sl": 0, "jt3sl": 0}, bills, [])
    assert d["bill_usage"] == 15 and d["meter_reading"] == 135
    assert d["previous_reading_date"] == date(2026, 1, 2)
    assert d["reading_date"] == date(2026, 3, 2) and d["bill_paid"] is True
    assert d["amount_due"] == 0 and d["year_usage"] == 25


def test_missing_or_malformed_data_never_becomes_zero():
    d = normalize({}, [], [{"hjje": "unknown"}])
    assert d["amount_due"] is None and d["balance"] is None
    assert d["year_usage"] is None and d["meter_reading"] is None
    with pytest.raises(WaterError):
        normalize({}, [], None)


def test_debt_sum_and_privacy():
    d = normalize(
        {"address": "PRIVATE", "openid": "PRIVATE"}, [], [{"hjje": "0.1元"}, {"hjje": "0.2元"}]
    )
    assert d["amount_due"] == 0.3 and d["unpaid_count"] == 2
    assert "PRIVATE" not in str(d)


@pytest.mark.parametrize(
    "url",
    [
        "https://evil.example/?companyid=yuhang&token=abcdefgh",
        "http://weixinbeginning.hzyhwater.com/?companyid=yuhang&token=abcdefgh",
        "https://weixinbeginning.hzyhwater.com:8080/?companyid=yuhang&token=abcdefgh",
        "https://weixinbeginning.hzyhwater.com/?companyid=other&token=abcdefgh",
        "https://weixinbeginning.hzyhwater.com/?companyid=yuhang&token=abcdefgh&token=ijklmnop",
    ],
)
def test_rejects_foreign_or_ambiguous_credentials(url):
    with pytest.raises(ValueError):
        parse_link(url)


def test_extract_token_only():
    assert (
        parse_link(
            "https://weixinbeginning.hzyhwater.com/app/home?companyid=yuhang&token=test-token-123&v=1"
        )
        == "test-token-123"
    )


def test_history_is_account_scoped_and_does_not_infer_payment_or_daily_usage():
    bill = dict(
        zdyf="2026-02",
        bccb="2026-02-02",
        hjje="0元",
        ysl="0吨",
        xzbz="交清",
        xzrq="2026-02-05",
        address="PRIVATE",
    )
    later = dict(bill, zdyf="2026-04", bccb="2026-04-02", hjje="5.70元", ysl="2吨")
    conflict = dict(bill, zdyf="2026-01")
    data = normalize(
        {"hh": "account"},
        [
            later,
            bill,
            bill,
            conflict,
            dict(conflict, hjje="7元"),
            dict(bill, hh="other", bccb="2026-06-02", zdyf="2026-06"),
        ],
        [],
    )
    assert data["bill_period"] == "2026-04"
    history = data["bill_history"]
    assert [r["bill_amount"] for r in history] == [0, 5.7]
    assert history[0]["bill_paid"] is True
    assert history[0]["reading_date"] == date(2026, 2, 2)
    assert not {"xzrq", "payment_date", "daily_usage", "hh", "address"} & history[0].keys()
    assert "PRIVATE" not in str(data)
