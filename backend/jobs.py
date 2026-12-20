"""Background jobs: one worker thread, real FFmpeg progress, real cancellation."""

from __future__ import annotations

import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

from .database import Database, utcnow
from .video.engine import Cancelled, EngineError

log = logging.getLogger(__name__)

Runner = Callable[[Callable[[float, str], None], threading.Event], dict[str, Any]]


class JobManager:
    """Runs exports off the request thread so the UI stays responsive."""

    def __init__(self, database: Database, workers: int = 1) -> None:
        self.db = database
        self.executor = ThreadPoolExecutor(max_workers=max(1, workers), thread_name_prefix="wesam-job")
        self._cancel_events: dict[str, threading.Event] = {}
        self._lock = threading.Lock()

    def recover(self) -> None:
        count = self.db.reset_stale_jobs()
        if count:
            log.warning("marked %s job(s) as failed after a restart", count)

    def submit(self, job_id: str, runner: Runner) -> None:
        event = threading.Event()
        with self._lock:
            self._cancel_events[job_id] = event
        self.executor.submit(self._run, job_id, runner, event)

    def cancel(self, job_id: str) -> bool:
        with self._lock:
            event = self._cancel_events.get(job_id)
        if not event:
            return False
        event.set()
        return True

    def _run(self, job_id: str, runner: Runner, event: threading.Event) -> None:
        self.db.update_job(job_id, status="running", started_at=utcnow(), progress=0.0, message="starting")

        def progress(value: float, stage: str) -> None:
            self.db.update_job(job_id, progress=max(0.0, min(0.99, value)), message=stage)

        try:
            result = runner(progress, event)
        except Cancelled:
            self.db.update_job(job_id, status="cancelled", message="cancelled", error="", finished_at=utcnow())
        except EngineError as exc:
            log.warning("job %s failed: %s", job_id, exc)
            self.db.update_job(job_id, status="failed", error=str(exc), message="failed", finished_at=utcnow())
        except Exception as exc:  # never leave a job hanging
            log.exception("job %s crashed", job_id)
            self.db.update_job(
                job_id, status="failed", error=f"{type(exc).__name__}: {exc}", message="failed", finished_at=utcnow()
            )
        else:
            self.db.update_job(
                job_id,
                status="done",
                progress=1.0,
                message="done",
                error="",
                output_path=result.get("output_path", ""),
                output_name=result.get("output_name", ""),
                finished_at=utcnow(),
            )
        finally:
            with self._lock:
                self._cancel_events.pop(job_id, None)

    def shutdown(self) -> None:
        with self._lock:
            for event in self._cancel_events.values():
                event.set()
        self.executor.shutdown(wait=False, cancel_futures=True)
