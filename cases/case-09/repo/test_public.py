from validator import validate


def test_valid_simple_username():
    assert validate("aaa") is True
