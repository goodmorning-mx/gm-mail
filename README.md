# gm-mail

`gm-mail` is the reusable Python backend client for GoodMorning Mail Sender. It
submits product-scoped messages and preserves the idempotency key across retries.

```python
from gm_mail import GMMailClient, RetryableMailError

client = GMMailClient(
    base_url="https://api.dev.mailsender.goodmorning.mx",
    product_token="read GM_MAIL_PRODUCT_TOKEN from backend-only configuration",
)
accepted = client.enqueue(
    payload={
        "message_type": "purchase_confirmation",
        "sender": "cv@example.net",
        "recipient": "customer@example.net",
        "template": {"name": "cv_purchase_confirmation", "version": "1", "variables": {}},
    },
    idempotency_key="cv:<order-id>:purchase_confirmation",
)
```

`RetryableMailError` means the caller should retain its durable intent and retry
with the same key. `PermanentMailError` means the request was rejected and needs
operator attention. Neither exception includes the request body or credential.
