from datetime import datetime, timezone
from typing import Any

from faststream.rabbit import RabbitBroker, RabbitMessage
from faststream.rabbit.schemas import Channel
from sqlalchemy import update
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.broker.config import (
    payments_dlq_exchange,
    payments_dlq_queue,
    payments_exchange,
    payments_new_queue,
    payments_retry_exchange,
    payments_retry_queue,
)
from app.config import settings
from app.logging import get_logger
from app.models.payment import Payment, PaymentStatus, WebhookStatus
from app.schemas.events import PaymentCreatedEvent
from app.services import payment_gateway, webhook_service

logger = get_logger(__name__)


def _get_retry_count(message: RabbitMessage) -> int:
    headers = message.raw_message.headers or {}
    return int(headers.get("x-retry-count", 0))


def _calculate_delay_ms(retry_count: int) -> int:
    """base_delay * multiplier^attempt → 5s, 15s"""
    return settings.retry_base_delay_ms * (settings.retry_multiplier**retry_count)


def setup_consumer(broker: RabbitBroker, session_factory: async_sessionmaker) -> None:
    @broker.subscriber(
        queue=payments_new_queue,
        exchange=payments_exchange,
        channel=Channel(prefetch_count=10),
    )
    async def process_payment(body: dict[str, Any], msg: RabbitMessage) -> None:
        retry_count = _get_retry_count(msg)
        event = PaymentCreatedEvent(**body)

        logger.info(
            "processing_payment",
            payment_id=event.payment_id,
            retry_count=retry_count,
        )

        try:
            # Gateway returns a definitive result: success=False means the payment
            # was declined (not a transient error), so we don't retry on failure.
            result = await payment_gateway.process_payment(
                payment_id=event.payment_id,
                amount=event.amount,
                currency=event.currency,
            )

            # Atomically update only if still pending (idempotency guard
            # against duplicate message delivery with at-least-once semantics).
            new_status = PaymentStatus.SUCCEEDED if result.success else PaymentStatus.FAILED
            async with session_factory() as session:
                res = await session.execute(
                    update(Payment)
                    .where(Payment.id == event.payment_id, Payment.status == PaymentStatus.PENDING.value)
                    .values(
                        status=new_status.value,
                        processed_at=datetime.now(timezone.utc),
                    )
                )
                await session.commit()

                if res.rowcount == 0:
                    logger.info("payment_already_processed", payment_id=event.payment_id)
                    await msg.ack()
                    return

            webhook_payload = {
                "payment_id": event.payment_id,
                "status": new_status.value,
                "amount": event.amount,
                "currency": event.currency,
            }
            webhook_ok = await webhook_service.deliver_webhook(
                url=event.webhook_url,
                payload=webhook_payload,
            )

            wh_status = WebhookStatus.SENT if webhook_ok else WebhookStatus.FAILED
            async with session_factory() as session:
                await session.execute(
                    update(Payment)
                    .where(Payment.id == event.payment_id)
                    .values(webhook_status=wh_status.value)
                )
                await session.commit()

            await msg.ack()
            logger.info(
                "payment_processed",
                payment_id=event.payment_id,
                status=new_status.value,
                webhook_status=wh_status.value,
            )

        except Exception:
            logger.exception("payment_processing_error", payment_id=event.payment_id, retry_count=retry_count)

            if retry_count < settings.retry_max_attempts - 1:
                delay_ms = _calculate_delay_ms(retry_count)
                logger.info(
                    "scheduling_retry",
                    payment_id=event.payment_id,
                    retry_count=retry_count + 1,
                    delay_ms=delay_ms,
                )
                await broker.publish(
                    message=body,
                    queue=payments_retry_queue,
                    exchange=payments_retry_exchange,
                    headers={"x-retry-count": retry_count + 1},
                    expiration=str(delay_ms),
                )
                await msg.ack()
            else:
                logger.error(
                    "payment_sent_to_dlq",
                    payment_id=event.payment_id,
                    retry_count=retry_count,
                )
                async with session_factory() as session:
                    await session.execute(
                        update(Payment)
                        .where(Payment.id == event.payment_id, Payment.status == PaymentStatus.PENDING.value)
                        .values(
                            status=PaymentStatus.FAILED.value,
                            processed_at=datetime.now(timezone.utc),
                        )
                    )
                    await session.commit()

                try:
                    await broker.publish(
                        message=body,
                        queue=payments_dlq_queue,
                        exchange=payments_dlq_exchange,
                        headers={"x-retry-count": retry_count + 1},
                    )
                except Exception:
                    logger.exception("dlq_publish_failed", payment_id=event.payment_id)

                await msg.ack()
