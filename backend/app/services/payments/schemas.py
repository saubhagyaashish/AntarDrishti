from pydantic import BaseModel


class OrderCheckoutResponse(BaseModel):
    order_id: str
    amount: int
    currency: str
    key_id: str


class SubscriptionCheckoutResponse(BaseModel):
    subscription_id: str
    key_id: str
