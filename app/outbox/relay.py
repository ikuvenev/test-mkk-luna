import asyncio
from datetime import datetime, timezone

from faststream.rabbit import RabbitBroker
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.broker.config import payments_exchange, payments_new_queue
from app.config import settings
from app.logging import get_logger
from app.models.outbox import OutboxEvent

logger = get_logger(__name__)


async def run_outbox_relay(broker: RabbitBroker, session_factory: async_sessionmaker) -> None:
    logger.info("outbox_relay_started", poll_interval=settings.outbox_poll_interval)

    while True:
        try:
            await _process_batch(broker, session_factory)
        except asyncio.CancelledError:
            logger.info("outbox_relay_stopping")
            raise
        except Exception:
            logger.exception("outbox_relay_error")

        await asyncio.sleep(settings.outbox_poll_interval)


async def _process_batch(broker: RabbitBroker, session_factory: async_sessionmaker) -> None:
    async with session_factory() as session:
        result = await session.execute(
            select(OutboxEvent)
            .where(OutboxEvent.processed_at.is_(None))
            .order_by(OutboxEvent.created_at)
            .limit(settings.outbox_batch_size)
            .with_for_update(skip_locked=True)
        )
        events = result.scalars().all()

        if not events:
            return

        for event in events:
            try:
                await broker.publish(
                    message=event.payload,
                    queue=payments_new_queue,
                    exchange=payments_exchange,
                )

                await session.execute(
                    update(OutboxEvent)
                    .where(OutboxEvent.id == event.id)
                    .values(processed_at=datetime.now(timezone.utc))
                )
                await session.commit()

                logger.info(
                    "outbox_event_published",
                    event_id=str(event.id),
                    aggregate_id=str(event.aggregate_id),
                    event_type=event.event_type,
                )
            except Exception:
                await session.rollback()
                logger.exception("outbox_event_publish_failed", event_id=str(event.id))
                break  # Retry the whole batch on next cycle
