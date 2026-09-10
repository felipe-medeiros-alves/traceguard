def test_price_int():
    from app import price

    assert price(1) == 10
