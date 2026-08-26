"""Typed wrapper around the razorpay-python SDK — every external
dependency call goes through a wrapper like this one, so swapping
payment providers later only touches this file.
"""

import razorpay

from app.core.config import Settings


class RazorpayClient:
    def __init__(self, settings: Settings):
        self._client = razorpay.Client(auth=(settings.payment.razorpay_key_id, settings.payment.razorpay_key_secret))
        self._webhook_secret = settings.payment.razorpay_webhook_secret

    def create_order(self, amount_inr: int, receipt: str, notes: dict[str, str]) -> dict:
        return self._client.order.create(
            {"amount": amount_inr * 100, "currency": "INR", "receipt": receipt, "notes": notes}
        )

    def create_subscription(self, plan_id: str, total_count: int, notes: dict[str, str]) -> dict:
        return self._client.subscription.create(
            {"plan_id": plan_id, "customer_notify": 1, "total_count": total_count, "notes": notes}
        )

    def verify_webhook_signature(self, raw_body: bytes, signature: str) -> bool:
        """`razorpay-python` requires the body as `str` (it re-encodes to
        bytes internally) — a documented footgun if you pass raw bytes
        or, worse, a re-serialized/parsed-then-dumped JSON string (which
        won't byte-for-byte match what Razorpay signed)."""
        try:
            self._client.utility.verify_webhook_signature(raw_body.decode("utf-8"), signature, self._webhook_secret)
            return True
        except razorpay.errors.SignatureVerificationError:
            return False
