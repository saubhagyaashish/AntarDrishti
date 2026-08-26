from typing import Annotated

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.services.payments.client import RazorpayClient


def get_razorpay_client(settings: Annotated[Settings, Depends(get_settings)]) -> RazorpayClient:
    return RazorpayClient(settings)
