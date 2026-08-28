def parse(payload: dict) -> str:
    return payload.get("customer_id", "")
