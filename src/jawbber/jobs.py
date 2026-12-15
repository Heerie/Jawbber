"""Run one long task at a time in the background, with progress and a stop button."""

import logging
import threading
from collections import deque
from collections.abc import Callable

from pydantic import BaseModel

from jawbber.errors import JawbberError

logger = logging.getLogger(__name__)


class JobStopped(Exception):
    """The user pressed Stop."""


class JobView(BaseModel):
    label: str
    running: bool
    done: int
    total: int
    log: list[str]
    error: str


class Job:
    def __init__(self, label: str) -> None:
        self.label = label
        self.running = True
        self.done = 0
        self.total = 0
        self.error = ""
        self._log: deque[str] = deque(maxlen=100)
        self._stop = threading.Event()

    @property
    def stopped(self) -> bool:
        return self._stop.is_set()

    def stop(self) -> None:
        self._stop.set()

    def wait(self, seconds: float) -> bool:
        """Pause. Returns True, right away, if the job is stopped."""
        return self._stop.wait(seconds)

    def log(self, message: str) -> None:
        self._log.append(message)

    def view(self) -> JobView:
        return JobView(
            label=self.label,
            running=self.running,
            done=self.done,
            total=self.total,
            log=list(self._log),
            error=self.error,
        )


class JobRunner:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.current: Job | None = None

    def start(self, label: str, work: Callable[[Job], object]) -> Job:
        with self._lock:
            if self.current and self.current.running:
                raise JawbberError(f"Wait for this to finish first: {self.current.label}.")
            job = self.current = Job(label)
        threading.Thread(target=self._run, args=(job, work), daemon=True).start()
        return job

    def end(self) -> None:
        """Stop the current job or, if it has finished, forget it."""
        with self._lock:
            if self.current and self.current.running:
                self.current.stop()
            else:
                self.current = None

    def _run(self, job: Job, work: Callable[[Job], object]) -> None:
        try:
            work(job)
        except JobStopped:
            job.log("Stopped")
        except JawbberError as error:
            job.error = str(error)
        except Exception as error:
            logger.exception("Job failed: %s", job.label)
            job.error = f"Something went wrong: {error}"
        finally:
            job.running = False
