"""Run long tasks in the background, with progress and a stop button."""

import logging
import threading
import time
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
    stopped: bool  # By the user, before it was finished.
    done: int
    total: int
    log: list[str]
    error: str
    cooldown: int  # Seconds until the next step, while the job is pausing on purpose.
    seconds_left: int | None  # An estimate, for jobs that pace themselves.


class Job:
    def __init__(self, label: str) -> None:
        self.label = label
        self.running = True
        self.done = 0
        self.total = 0
        self.error = ""
        self.pace = 0.0  # Typical seconds between steps, for the estimate. 0 means unknown.
        self._log: deque[str] = deque(maxlen=100)
        self._stop = threading.Event()
        self._resumes_at = 0.0

    @property
    def stopped(self) -> bool:
        return self._stop.is_set()

    def stop(self) -> None:
        self._stop.set()

    def wait(self, seconds: float) -> bool:
        """Pause. Returns True, right away, if the job is stopped."""
        return self._stop.wait(seconds)

    def cool_down(self, seconds: float) -> bool:
        """Pause, and show people how long for. Returns True, right away, if the job is stopped.

        This keeps to the clock if the computer sleeps. A single long wait would overrun by however
        long it slept.
        """
        self._resumes_at = time.time() + seconds
        try:
            while (left := self._resumes_at - time.time()) > 0 and not self.wait(min(left, 30)):
                pass
            return self.stopped
        finally:
            self._resumes_at = 0.0

    def log(self, message: str) -> None:
        self._log.append(message)

    def view(self) -> JobView:
        cooldown = max(self._resumes_at - time.time(), 0)
        return JobView(
            label=self.label,
            running=self.running,
            stopped=self.stopped,
            done=self.done,
            total=self.total,
            log=list(self._log),
            error=self.error,
            cooldown=round(cooldown),
            seconds_left=round(cooldown + max(self.total - self.done - 1, 0) * self.pace)
            if self.pace and self.running
            else None,
        )


class JobRunner:
    """Runs one job at a time."""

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
            pass
        except JawbberError as error:
            job.error = str(error)
        except Exception as error:
            logger.exception("Job failed: %s", job.label)
            job.error = f"Something went wrong: {error}"
        finally:
            if job.stopped:
                job.log("Stopped")
            job.running = False
