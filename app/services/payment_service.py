import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.logging import get_logger
from app.models.outbox import OutboxEvent
from app.models.payment import Payment
from app.schemas.payment import CreatePaymentRequest

logger = get_logger(__name__)


async def create_payment(session: AsyncSession, data: CreatePaymentRequest, idempotency_key: str) -> Payment:
    result = await session.execute(select(Payment).where(Payment.idempotency_key == idempotency_key))
    existing = result.scalar_one_or_none()
    if existing is not None:
        logger.info("idempotent_request", idempotency_key=idempotency_key, payment_id=str(existing.id))
        return existing

    payment_id = uuid.uuid4()

    payment = Payment(
        id=payment_id,
        amount=data.amount,
        currency=data.currency.value,
        description=data.description,
        metadata_=data.metadata,
        webhook_url=str(data.webhook_url),
        idempotency_key=idempotency_key,
    )
    session.add(payment)

    outbox_event = OutboxEvent(
        aggregate_id=payment_id,
        event_type="payment.created",
        payload={
            "payment_id": str(payment_id),
            "amount": str(data.amount),
            "currency": data.currency.value,
            "webhook_url": str(data.webhook_url),
            "idempotency_key": idempotency_key,
        },
    )
    session.add(outbox_event)

    try:
        await session.commit()
    except IntegrityError:
        # Race condition: another request with the same key committed first
        await session.rollback()
        result = await session.execute(select(Payment).where(Payment.idempotency_key == idempotency_key))
        existing = result.scalar_one()
        logger.info("idempotent_race_condition", idempotency_key=idempotency_key, payment_id=str(existing.id))
        return existing

    await session.refresh(payment)
    logger.info("payment_created", payment_id=str(payment.id), amount=str(data.amount), currency=data.currency.value)
    return payment


async def get_payment(session: AsyncSession, payment_id: uuid.UUID) -> Payment | None:
    result = await session.execute(select(Payment).where(Payment.id == payment_id))
    return result.scalar_one_or_none()
