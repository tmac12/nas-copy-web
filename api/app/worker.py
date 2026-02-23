from redis import Redis
from rq import Worker

from app.settings import QUEUE_NAME, REDIS_URL


if __name__ == "__main__":
    redis = Redis.from_url(REDIS_URL)
    worker = Worker([QUEUE_NAME], connection=redis)
    worker.work(with_scheduler=False)
