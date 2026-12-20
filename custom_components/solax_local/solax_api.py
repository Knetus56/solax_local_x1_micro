from __future__ import annotations

import base64
import json
import logging
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)

_REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=5)
_TOKEN_USER = "admin"


def _build_token(serial: str) -> str:
    return base64.b64encode(f"{_TOKEN_USER}:{serial}".encode("ascii")).decode("ascii")


async def _post_api(
    session: aiohttp.ClientSession,
    host: str,
    serial: str,
    path: str,
    body: str,
    label: str,
) -> dict[str, Any] | None:
    try:
        async with session.post(
            f"http://{host}{path}",
            data=body.encode("ascii"),
            headers={"token": _build_token(serial), "Content-Type": "application/json"},
            timeout=_REQUEST_TIMEOUT,
        ) as response:
            if response.status != 200:
                _LOGGER.debug("%s: bad status %d", label, response.status)
                return None
            raw = await response.read()
            parsed = json.loads(raw.decode("utf-8", errors="ignore"))
            if not isinstance(parsed, dict):
                _LOGGER.debug("%s: unexpected response type: %r", label, parsed)
                return None
            return parsed
    except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
        _LOGGER.debug("%s: request failed: %s", label, exc)
        return None


async def get_ap_visibility(session: aiohttp.ClientSession, host: str, serial: str) -> bool | None:
    data = await _post_api(session, host, serial, "/api/sys/info", "", "get_ap_visibility")
    if data is None or data.get("code") != 0:
        _LOGGER.debug("get_ap_visibility: unexpected response: %r", data)
        return None
    net_set = data.get("data", {}).get("netSet")
    if not isinstance(net_set, list) or not net_set:
        _LOGGER.debug("get_ap_visibility: no netSet in response")
        return None
    show = net_set[0].get("show")
    if show is None:
        return None
    return bool(show)


async def set_ap_visibility(session: aiohttp.ClientSession, host: str, serial: str, visible: bool) -> bool:
    body = json.dumps({"show": 1 if visible else 0})
    data = await _post_api(session, host, serial, "/api/wifi/setSsidVisibility", body, "set_ap_visibility")
    return data is not None and data.get("code") == 0
