import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "repo"))

from timeutil import is_expired


def test_naive_token_expires_against_utc_now():
    ts = datetime(2026, 8, 28, 10, 0)
    now = datetime(2026, 8, 28, 12, 0, tzinfo=timezone.utc)
    assert is_expired(ts, now) is True
