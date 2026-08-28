from datetime import datetime, timezone

from timeutil import is_expired


def test_future_token_not_expired():
    ts = datetime(2026, 12, 1, tzinfo=timezone.utc)
    now = datetime(2026, 8, 28, tzinfo=timezone.utc)
    assert is_expired(ts, now) is False
