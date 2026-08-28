from counter import increment


def test_increment_advances():
    before = increment()
    after = increment()
    assert after == before + 1
