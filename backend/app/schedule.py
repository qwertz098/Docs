"""Time slots of a rhythm (daily, weekly, monthly at a time of day), shared by scheduled backups and integrity runs.

A job is due when its newest slot is later than its last run; a slot missed while Docs was stopped runs at the next
check (once, not once per missed slot)."""
from datetime import datetime, timedelta

RHYTHMS = ("daily", "weekly", "monthly")


def _at(day: datetime, time: str) -> datetime:
    h, m = (int(x) for x in (time or "02:30").split(":")[:2])
    return day.replace(hour=h, minute=m, second=0, microsecond=0)


def last_slot(rhythm: str, time: str, now: datetime, weekday: int = 0, day: int = 1) -> datetime:
    """The newest slot at or before `now` (local time). weekday: 0 = Monday; day: 1–28."""
    slot = _at(now, time)
    if rhythm == "weekly":
        slot -= timedelta(days=(slot.weekday() - weekday) % 7)
        if slot > now:
            slot -= timedelta(days=7)
    elif rhythm == "monthly":
        slot = slot.replace(day=max(1, min(day, 28)))
        if slot > now:
            prev = slot.replace(day=1) - timedelta(days=1)
            slot = prev.replace(day=max(1, min(day, 28)))
    elif slot > now:
        slot -= timedelta(days=1)
    return slot


def next_slot(rhythm: str, time: str, now: datetime, weekday: int = 0, day: int = 1) -> datetime:
    probe = now
    for _ in range(40):
        probe += timedelta(days=1)
        s = last_slot(rhythm, time, probe, weekday, day)
        if s > now:
            return s
    return now


def due(rhythm: str, time: str, last_run: str | None, now: datetime, weekday: int = 0, day: int = 1) -> bool:
    slot = last_slot(rhythm, time, now, weekday, day)
    return last_run is None or datetime.fromisoformat(last_run) < slot


def interval_due(last_run: datetime | None, minutes: int, now: datetime | None = None) -> bool:
    """Mailboxes and folder sources: due when never run or `minutes` have passed since the last run (naive = UTC)."""
    from datetime import timezone
    now = now or datetime.now(timezone.utc)
    if last_run is None:
        return True
    if last_run.tzinfo is None:
        last_run = last_run.replace(tzinfo=timezone.utc)
    return (now - last_run).total_seconds() >= minutes * 60
