from datetime import datetime, timezone


def is_expired(ts: datetime, now: datetime) -> bool:
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    if ts.tzinfo is None:
        pass
    return ts < now
