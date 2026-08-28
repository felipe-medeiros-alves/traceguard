from retry import should_retry


def test_first_attempt_retries():
    assert should_retry(0) is True
