from faststream.rabbit import RabbitBroker

from app.config import settings


def create_broker() -> RabbitBroker:
    return RabbitBroker(url=settings.rabbitmq_url)
