from faststream import FastStream

from app.broker.config import declare_topology
from app.broker.connection import create_broker
from app.database import async_session_factory
from app.logging import setup_logging
from app.services.webhook_service import close_client
from app.worker.consumer import setup_consumer

setup_logging()

broker = create_broker()
app = FastStream(broker)

setup_consumer(broker, async_session_factory)


@app.after_startup
async def on_startup() -> None:
    await declare_topology(broker)


@app.after_shutdown
async def on_shutdown() -> None:
    await close_client()
