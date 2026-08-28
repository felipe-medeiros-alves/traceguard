from flags import DEFAULT_FLAGS, enabled


def test_new_checkout_flag_configured():
    assert "new_checkout" in DEFAULT_FLAGS
    assert isinstance(enabled("new_checkout"), bool)
