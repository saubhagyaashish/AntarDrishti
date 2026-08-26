"""RQ worker entrypoint. Run locally with:

    python -m app.worker

RQ's plain `Worker` forks a subprocess per job (`os.fork()`) for crash
isolation — this genuinely does not work on Windows (verified directly:
it raises `AttributeError: module 'os' has no attribute 'fork'` on this
dev machine, not just a theoretical incompatibility). It also breaks on
macOS local dev: once the objc runtime / TensorFlow frameworks are
loaded, `os.fork()` crashes the work-horse with
`objc_initializeAfterForkError` (signal 6). `SimpleWorker` runs jobs
in-process instead, which is what makes local Windows/macOS dev work at
all, at the cost of losing that isolation — a job crash there takes the
worker down with it. Real deployment (presumably Linux) should use the
fork-based `Worker` for that isolation; this picks SimpleWorker for
Windows and for development environments, falling back to the forking
Worker in production.
"""

import sys

from rq import SimpleWorker, Worker

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.queue import READINGS_QUEUE, get_sync_redis

# Every domain's SQLAlchemy models must be imported here, same as
# alembic/env.py and tests/conftest.py — a model's table only registers
# on Base.metadata once its module is imported. Without this, whichever
# job type happens to run *first* in a fresh worker process determines
# which models are loaded, and any FK a job's own row type has to a
# table from an unimported module fails to resolve (found live: an
# OcrRequest — whose module never imports profile.models — couldn't
# resolve its FK to `users` when it ran before any reading job had).
from app.services.chart_calc.models import ChartCache  # noqa: F401
from app.services.entitlement.models import (  # noqa: F401
    CreditTransaction,
    DayPass,
    OcrRequest,
    PalmAnalysisRequest,
    ReadingRequest,
    Subscription,
    Wallet,
)
from app.services.payments.models import ProcessedWebhookEvent  # noqa: F401
from app.services.profile.models import BirthProfile, User  # noqa: F401


def main() -> None:
    # Worker is a separate process from the API — logging must be
    # configured here too, not just in app/main.py.
    settings = get_settings()
    configure_logging(settings)
    # SimpleWorker (no fork) on Windows (no os.fork) and in development
    # (macOS objc fork-safety crash). Production uses the forking Worker.
    worker_class = (
        SimpleWorker
        if sys.platform == "win32" or settings.core.environment == "development"
        else Worker
    )
    worker = worker_class([READINGS_QUEUE], connection=get_sync_redis())
    worker.work()


if __name__ == "__main__":
    main()
