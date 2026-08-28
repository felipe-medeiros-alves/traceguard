from handler import handle


def test_handle_returns_tuple():
    status, body = handle()
    assert isinstance(status, int)
    assert isinstance(body, str)
