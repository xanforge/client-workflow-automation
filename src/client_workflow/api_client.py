"""External API client using only the standard library.

The endpoint is configurable via the ``API_URL`` environment variable (or an
explicit argument) -- nothing is hardcoded. Demo mode never touches the
network and needs no API key.
"""
from __future__ import annotations

import asyncio
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass(frozen=True)
class APIResult:
    success: bool
    status_code: int | None
    external_id: str | None
    error: str | None
    simulated: bool = False


def demo_result(record_id: str) -> APIResult:
    """Offline, clearly-labelled simulated API success for demo mode."""
    return APIResult(
        success=True,
        status_code=None,
        external_id=f"DEMO-{record_id[:8]}",
        error=None,
        simulated=True,
    )


def build_payload(record_id, customer, email, product, amount) -> dict:
    return {
        "record_id": record_id,
        "customer": customer,
        "email": email,
        "product": product,
        "amount": amount,
    }


def send_record_sync(
    record_id: str,
    customer: str,
    email: str,
    product: str,
    amount: float,
    *,
    api_url: str | None = None,
    api_key: str | None = None,
    timeout: float = 10.0,
    opener=None,
) -> APIResult:
    url = api_url or os.getenv("API_URL")
    if not url:
        return APIResult(False, None, None,
                         "API_URL is not configured. Set API_URL in your "
                         "environment/.env, or run with --demo for an "
                         "offline simulated run.")
    if not url.lower().startswith(("https://", "http://")):
        return APIResult(False, None, None, "API_URL must start with http:// or https://")
    payload = build_payload(record_id, customer, email, product, amount)
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    key = api_key if api_key is not None else os.getenv("API_KEY")
    if key:
        headers["Authorization"] = f"Bearer {key}"
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers=headers, method="POST",
    )
    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(request, timeout=timeout) as response:
            status = int(getattr(response, "status", 200))
            body = response.read()
        external_id = None
        if body:
            try:
                data = json.loads(body.decode("utf-8", "replace"))
                if isinstance(data, dict) and data.get("id") is not None:
                    external_id = str(data["id"])
            except (ValueError, UnicodeDecodeError):
                external_id = None
        if 200 <= status < 300:
            return APIResult(True, status, external_id, None)
        return APIResult(False, status, None, f"API returned HTTP {status}")
    except urllib.error.HTTPError as exc:
        return APIResult(False, exc.code, None, f"API returned HTTP {exc.code}")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return APIResult(False, None, None, f"API request failed: {exc}")


async def send_record(record_id, customer, email, product, amount, **kwargs) -> APIResult:
    """Async wrapper kept for compatibility with the original API."""
    return await asyncio.to_thread(
        send_record_sync, record_id, customer, email, product, amount, **kwargs
    )
