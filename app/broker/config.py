from faststream.rabbit import ExchangeType, RabbitExchange, RabbitQueue


payments_exchange = RabbitExchange(
    name="payments.exchange",
    type=ExchangeType.DIRECT,
    durable=True,
)

payments_retry_exchange = RabbitExchange(
    name="payments.retry.exchange",
    type=ExchangeType.DIRECT,
    durable=True,
)

payments_dlq_exchange = RabbitExchange(
    name="payments.dlq.exchange",
    type=ExchangeType.DIRECT,
    durable=True,
)


payments_new_queue = RabbitQueue(
    name="payments.new",
    durable=True,
    routing_key="payments.new",
)

payments_retry_queue = RabbitQueue(
    name="payments.retry",
    durable=True,
    routing_key="payments.retry",
    arguments={
        "x-dead-letter-exchange": "payments.exchange",
        "x-dead-letter-routing-key": "payments.new",
    },
)

payments_dlq_queue = RabbitQueue(
    name="payments.dlq",
    durable=True,
    routing_key="payments.dlq",
)

ALL_EXCHANGES = [payments_exchange, payments_retry_exchange, payments_dlq_exchange]
ALL_QUEUES = [payments_new_queue, payments_retry_queue, payments_dlq_queue]


async def declare_topology(broker) -> None:
    for exchange in ALL_EXCHANGES:
        await broker.declare_exchange(exchange)
    for queue in ALL_QUEUES:
        await broker.declare_queue(queue)
