import inspect

from client import fetch


def test_fetch_callable():
    assert callable(fetch)
    assert "urlopen" in inspect.getsource(fetch)
