import asyncio
import random
from dataclasses import dataclass

from app.logging import get_logger

logger = get_logger(__name__)


@dataclass
class GatewayResult:
    success: bool
    message: str


async def process_payment(payment_id: str, amount: str, currency: str) -> GatewayResult:
    """Emulate external payment gateway processing.

    Delay: 2-5 seconds.
    Success rate: 90%.
    """
    delay = random.uniform(2.0, 5.0)
    await asyncio.sleep(delay)

    success = random.random() < 0.9

    if success:
        logger.info("gateway_success", payment_id=payment_id, delay=f"{delay:.1f}s")
        return GatewayResult(success=True, message="Payment processed successfully")
    else:
        logger.warning("gateway_failure", payment_id=payment_id, delay=f"{delay:.1f}s")
        return GatewayResult(success=False, message="Payment processing failed at gateway")
