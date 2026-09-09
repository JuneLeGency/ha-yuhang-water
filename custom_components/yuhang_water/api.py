"""Only the four read endpoints used by the official portal are supported."""

import asyncio
import json

import aiohttp

from .const import BASE_URL, HOST
from .models import AuthError, WaterError, normalize

READ_PATHS = frozenset(
    {"/mobile/info", "/api/cust/getHhInfo", "/mobile/buss/getWaterBill", "/mobile/buss/getOweBill"}
)


class WaterApi:
    def __init__(self, session: aiohttp.ClientSession, token: str):
        self.session = session
        self._token = token

    async def _read(self, path: str, params: dict) -> dict:
        if path not in READ_PATHS:
            raise WaterError("Unsupported endpoint")
        try:
            async with self.session.post(
                BASE_URL + path,
                params=params,
                data=b"",
                allow_redirects=False,
                headers={
                    "AccessToken": self._token,
                    "User-Agent": "Mozilla/5.0",
                    "Accept": "application/json, text/plain, */*",
                    "Referer": f"https://{HOST}/app/",
                },
                timeout=aiohttp.ClientTimeout(total=30),
            ) as response:
                if response.status == 401:
                    raise AuthError("Authorization expired")
                if response.status != 200:
                    raise WaterError(f"Portal HTTP {response.status}")
                data = await response.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, json.JSONDecodeError, UnicodeError):
            raise WaterError("Unable to read water portal") from None
        if not isinstance(data, dict):
            raise WaterError("Unexpected portal response")
        if str(data.get("status")) == "10001":
            raise AuthError("Authorization expired")
        if str(data.get("status")) != "1":
            raise WaterError("Water portal rejected query")
        return data

    async def accounts(self) -> list[dict]:
        data = await self._read("/mobile/info", {"client": "app"})
        items = data.get("mapItems")
        if not isinstance(items, dict) or not isinstance(items.get("binders"), list):
            raise WaterError("Unexpected account response")
        return [
            {"account": str(b["hh"]), "bussystem": b.get("bussystem") or ""}
            for b in items["binders"]
            if isinstance(b, dict) and b.get("hh") and b.get("companyid") == "yuhang"
        ]

    async def fetch(self, account: str) -> dict:
        accounts = await self.accounts()
        bound = next((b for b in accounts if b["account"] == account), None)
        if bound is None:
            raise AuthError("Account is no longer bound")
        info = await self._read(
            "/api/cust/getHhInfo", {"hh": account, "bussystem": bound["bussystem"]}
        )
        bills = await self._read("/mobile/buss/getWaterBill", {"hh": account})
        owed = await self._read("/mobile/buss/getOweBill", {"hh": account})
        if not isinstance(info.get("content"), dict) or str(info["content"].get("hh")) != account:
            raise WaterError("Account response mismatch")
        return normalize(info["content"], bills.get("items"), owed.get("items"))
