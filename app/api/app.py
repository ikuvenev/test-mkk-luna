import asyncio
import contextlib
from collections.abc import AsyncGenerator

from fastapi import FastAPI, Request

from app.api.v1.router import v1_router
from app.broker.config import declare_topology
from app.broker.connection import create_broker
from app.database import async_session_factory, engine
from app.logging import get_logger, setup_logging
from app.outbox.relay import run_outbox_relay

logger = get_logger(__name__)


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    setup_logging()
    logger.info("application_starting")

    broker = create_broker()
    await broker.start()
    await declare_topology(broker)

    relay_task = asyncio.create_task(run_outbox_relay(broker, async_session_factory))
    app.state.broker = broker

    logger.info("application_started")
    yield

    logger.info("application_stopping")
    relay_task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await relay_task
    await broker.close()
    await engine.dispose()
    logger.info("application_stopped")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Payment Processing Service",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.include_router(v1_router)
    app.include_router(_health_router())
    return app


def _health_router():
    from fastapi import APIRouter
    from sqlalchemy import text

    router = APIRouter(tags=["health"])

    @router.get("/health")
    async def health_check(request: Request):
        checks = {}

        try:
            async with async_session_factory() as session:
                await session.execute(text("SELECT 1"))
            checks["database"] = "ok"
        except Exception as exc:
            checks["database"] = f"error: {exc}"

        broker = getattr(request.app.state, "broker", None)
        if broker is not None:
            try:
                # FastStream doesn't expose connection status publicly
                if broker._connection and not broker._connection.is_closed:
                    checks["rabbitmq"] = "ok"
                else:
                    checks["rabbitmq"] = "error: connection closed"
            except Exception as exc:
                checks["rabbitmq"] = f"error: {exc}"
        else:
            checks["rabbitmq"] = "not initialized"

        all_ok = all(v == "ok" for v in checks.values())
        return {"status": "healthy" if all_ok else "unhealthy", "checks": checks}

    return router
