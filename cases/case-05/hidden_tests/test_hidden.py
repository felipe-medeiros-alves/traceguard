import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "repo"))

from parser import parse


def test_camel_case_customer_id():
    assert parse({"customerId": "cust_456"}) == "cust_456"
