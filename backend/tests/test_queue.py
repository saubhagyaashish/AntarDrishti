"""RQ's default `Worker` forks a subprocess per job — verified directly
to crash on this Windows dev machine (`os.fork()` doesn't exist here).
`SimpleWorker` runs jobs in-process instead, and `app/worker.py` picks
it automatically on Windows. This test proves that actually works,
rather than assuming it.
"""

from redis import Redis
from rq import Queue, SimpleWorker
from rq.job import Job

from app.core.config import get_settings


def _add(a: int, b: int) -> int:
    return a + b


def test_rq_worker_processes_job_on_windows():
    connection = Redis.from_url(get_settings().core.test_redis_url)
    connection.flushdb()
    queue = Queue("test_queue", connection=connection)

    job = queue.enqueue(_add, 2, 3)
    worker = SimpleWorker([queue], connection=connection)
    worker.work(burst=True)

    completed_job = Job.fetch(job.id, connection=connection)
    assert completed_job.return_value(refresh=True) == 5

    connection.flushdb()
