_count = 0


def increment() -> int:
    global _count
    _count += 1
    return _count
