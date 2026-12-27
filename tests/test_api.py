import asyncio
import json

import pytest
from yuhang_water.api import WaterApi
from yuhang_water.models import AuthError, WaterError


class Response:
    def __init__(self, status, data):
        self.status, self.data = status, data

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def json(self, **kwargs):
        if isinstance(self.data, Exception):
            raise self.data
        return self.data


class Session:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def post(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.responses.pop(0)


@pytest.mark.parametrize(
    "response,error",
    [
        (Response(200, {"status": "10001", "message": "SECRET"}), AuthError),
        (Response(401, {}), AuthError),
        (Response(403, {}), WaterError),
        (Response(302, {}), WaterError),
        (Response(200, {"status": "0", "message": "SECRET"}), WaterError),
        (Response(200, json.JSONDecodeError("SECRET", "SECRET", 0)), WaterError),
    ],
)
def test_errors_are_sanitized(response, error):
    with pytest.raises(error) as e:
        asyncio.run(WaterApi(Session(response), "SECRET").accounts())
    assert "SECRET" not in str(e.value)


def test_no_arbitrary_endpoints_or_credential_redirects():
    session = Session(Response(200, {"status": "1", "mapItems": {"binders": []}}))
    api = WaterApi(session, "SECRET")
    asyncio.run(api.accounts())
    url, kwargs = session.calls[0]
    assert kwargs["allow_redirects"] is False and kwargs.get("ssl") is not False
    assert "SECRET" not in url and kwargs["headers"]["AccessToken"] == "SECRET"
    with pytest.raises(WaterError):
        asyncio.run(api._read("/payment", {}))
    assert len(session.calls) == 1


def test_unbound_account_is_never_queried():
    session = Session(Response(200, {"status": "1", "mapItems": {"binders": []}}))
    with pytest.raises(AuthError):
        asyncio.run(WaterApi(session, "SECRET").fetch("1234567"))
    assert len(session.calls) == 1


def test_fetch_reuses_bill_list_without_extra_requests():
    account = "001234"
    session = Session(
        Response(
            200, {"status": "1", "mapItems": {"binders": [{"companyid": "yuhang", "hh": account}]}}
        ),
        Response(200, {"status": "1", "content": {"hh": account}}),
        Response(
            200,
            {
                "status": "1",
                "items": [
                    {"zdyf": "2026-04", "bccb": "2026-04-02", "hjje": "8元"},
                    {"zdyf": "2026-02", "bccb": "2026-02-02", "hjje": "3元"},
                ],
            },
        ),
        Response(200, {"status": "1", "items": []}),
    )
    result = asyncio.run(WaterApi(session, "SECRET").fetch(account))
    assert len(session.calls) == 4
    assert result["bill_amount"] == 8
    assert [row["bill_amount"] for row in result["bill_history"]] == [3, 8]
    assert account not in repr(result)
