def handle() -> tuple[int, str]:
    try:
        raise ValueError("downstream failed")
    except ValueError:
        return 200, ""
