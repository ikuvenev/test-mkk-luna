import asyncio
from typing import Any

import httpx

from app.config import settings
from app.logging import get_logger

logger = get_logger(__name__)

_client: httpx.AsyncClient | None = None


def get_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(
            timeout=settings.webhook_timeout,
            limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
        )
    return _client


async def close_client() -> None:
    global _client
    if _client is not None and not _client.is_closed:
        await _client.aclose()
        _client = None


async def deliver_webhook(url: str, payload: dict[str, Any]) -> bool:
    """Deliver webhook notification with exponential backoff retries."""
    client = get_client()
    for attempt in range(settings.webhook_max_retries):
        try:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            logger.info("webhook_delivered", url=url, attempt=attempt + 1)
            return True
        except httpx.HTTPError as exc:
            logger.warning(
                "webhook_attempt_failed",
                url=url,
                attempt=attempt + 1,
                max_retries=settings.webhook_max_retries,
                error=str(exc),
            )
            if attempt < settings.webhook_max_retries - 1:
                await asyncio.sleep(2**attempt)

    logger.error("webhook_delivery_failed", url=url, max_retries=settings.webhook_max_retries)
    return False
