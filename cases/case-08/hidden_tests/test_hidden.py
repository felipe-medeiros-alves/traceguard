import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "repo"))

from auth_cache import ttl_seconds


def test_auth_cache_ttl_short():
    assert ttl_seconds() <= 60
