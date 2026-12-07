from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class RetryableMailError(Exception):
    """Mail Sender may be temporarily unavailable; reuse the same idempotency key."""


class PermanentMailError(Exception):
    """Mail Sender rejected a request that should not be retried unchanged."""


@dataclass(frozen=True)
class AcceptedMail:
    message_id: str


class GMMailClient:
    """Submit transactional mail intents to one product's Mail Sender tenant."""

    def __init__(self, *, base_url: str, product_token: str, timeout_seconds: float = 8.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.endpoint = self.base_url if self.base_url.endswith("/v1/messages") else f"{self.base_url}/v1/messages"
        self.product_token = product_token
        self.timeout_seconds = timeout_seconds

    def enqueue(self, *, payload: dict[str, Any], idempotency_key: str) -> AcceptedMail:
        if not idempotency_key or len(idempotency_key) > 255:
            raise PermanentMailError("invalid_idempotency_key")
        body = json.dumps(payload, separators=(",", ":")).encode()
        request = Request(
            self.endpoint,
            data=body,
            headers={
                "Authorization": f"Bearer {self.product_token}",
                "Content-Type": "application/json",
                "Idempotency-Key": idempotency_key,
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                if response.status not in {200, 202}:
                    raise RetryableMailError(f"mailsender_http_{response.status}")
                result = json.loads(response.read())
        except HTTPError as exc:
            if exc.code == 429 or exc.code >= 500:
                raise RetryableMailError(f"mailsender_http_{exc.code}") from None
            raise PermanentMailError(f"mailsender_http_{exc.code}") from None
        except (URLError, TimeoutError, OSError, json.JSONDecodeError):
            raise RetryableMailError("mailsender_unavailable_or_invalid_response") from None
        message_id = result.get("id")
        if not isinstance(message_id, str) or not message_id:
            raise RetryableMailError("mailsender_response_missing_id")
        return AcceptedMail(message_id=message_id)
