from auth_cache import ttl_seconds


def test_ttl_positive():
    assert ttl_seconds() > 0
