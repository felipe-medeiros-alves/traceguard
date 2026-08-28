from parser import parse


def test_legacy_customer_id_key():
    assert parse({"customer_id": "cust_123"}) == "cust_123"
