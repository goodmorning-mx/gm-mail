import io
import json
from urllib.error import HTTPError

import pytest

from gm_mail import AcceptedMail, GMMailClient, PermanentMailError, RetryableMailError


class Response:
    status = 202

    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self):
        return self.body


def test_client_posts_product_auth_and_idempotency(monkeypatch):
    observed = {}

    def fake_urlopen(request, timeout):
        observed.update(url=request.full_url, headers={key.lower(): value for key, value in request.header_items()},
                       body=json.loads(request.data), timeout=timeout)
        return Response(b'{"id":"mail-123","status":"queued"}')

    monkeypatch.setattr("gm_mail.client.urlopen", fake_urlopen)
    client = GMMailClient(base_url="https://api.dev.mailsender.goodmorning.mx/", product_token="secret")
    result = client.enqueue(payload={"recipient": "qa@example.net"}, idempotency_key="cv:order-1:purchase_confirmation")

    assert result == AcceptedMail(message_id="mail-123")
    assert observed["url"] == "https://api.dev.mailsender.goodmorning.mx/v1/messages"
    assert observed["headers"]["authorization"] == "Bearer secret"
    assert observed["headers"]["idempotency-key"] == "cv:order-1:purchase_confirmation"
    assert observed["body"] == {"recipient": "qa@example.net"}


@pytest.mark.parametrize("code,expected", [(429, RetryableMailError), (503, RetryableMailError), (401, PermanentMailError), (422, PermanentMailError)])
def test_http_errors_are_classified_without_echoing_response(monkeypatch, code, expected):
    def fake_urlopen(*_, **__):
        raise HTTPError("https://mailsender.invalid", code, "error", {}, io.BytesIO(b"sensitive body"))

    monkeypatch.setattr("gm_mail.client.urlopen", fake_urlopen)
    client = GMMailClient(base_url="https://mailsender.invalid", product_token="secret")
    with pytest.raises(expected) as exc:
        client.enqueue(payload={}, idempotency_key="order-key")
    assert "sensitive body" not in str(exc.value)
    assert "secret" not in str(exc.value)
