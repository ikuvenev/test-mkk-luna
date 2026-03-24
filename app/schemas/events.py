from pydantic import BaseModel


class PaymentCreatedEvent(BaseModel):
    payment_id: str
    amount: str
    currency: str
    webhook_url: str
    idempotency_key: str
