import time

from jawbber.jobs import Job, JobRunner


def test_a_cooldown_is_visible_while_it_lasts() -> None:
    job = Job("test")
    job.total, job.pace = 3, 60
    assert (job.view().cooldown, job.view().seconds_left) == (0, 120)

    runner = JobRunner()
    runner.start("Sending", lambda job: job.cool_down(30))
    time.sleep(0.2)
    assert runner.current and runner.current.view().cooldown in (29, 30)
    runner.end()
    time.sleep(0.2)
    assert not runner.current.running
    view = runner.current.view()
    assert (view.stopped, view.cooldown, view.log) == (True, 0, ["Stopped"])


def test_an_estimate_needs_a_pace() -> None:
    job = Job("test")
    job.total = 3
    assert job.view().seconds_left is None
