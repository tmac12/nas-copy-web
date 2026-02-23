from redis import Redis
from rq import Queue

from app.settings import QUEUE_NAME, REDIS_URL


def get_queue() -> Queue:
    redis = Redis.from_url(REDIS_URL)
    return Queue(QUEUE_NAME, connection=redis)
