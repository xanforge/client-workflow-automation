from dataclasses import dataclass

import httpx


@dataclass(frozen=True)
class APIResult:
    success: bool
    status_code: int | None
    external_id: str | None
    error: str | None


API_URL = "https://jsonplaceholder.typicode.com/posts"


async def send_record(
    record_id: str,
    customer: str,
    email: str,
    product: str,
    amount: float,
    timeout: float = 10.0,
) -> APIResult:
    payload = {
        "record_id": record_id,
        "customer": customer,
        "email": email,
        "product": product,
        "amount": amount,
    }

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                API_URL,
                json=payload,
            )

        if 200 <= response.status_code < 300:
            data = response.json()

            return APIResult(
                success=True,
                status_code=response.status_code,
                external_id=str(data.get("id")),
                error=None,
            )

        return APIResult(
            success=False,
            status_code=response.status_code,
            external_id=None,
            error=(
                f"API returned HTTP "
                f"{response.status_code}"
            ),
        )

    except httpx.HTTPError as exc:
        return APIResult(
            success=False,
            status_code=None,
            external_id=None,
            error=f"API request failed: {exc}",
        )
