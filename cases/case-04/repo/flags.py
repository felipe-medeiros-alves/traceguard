DEFAULT_FLAGS = {"new_checkout": True}


def enabled(name: str) -> bool:
    return DEFAULT_FLAGS.get(name, True)
