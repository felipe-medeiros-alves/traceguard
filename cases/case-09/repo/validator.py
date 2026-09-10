import re

PATTERN = re.compile(r"^(a+)+$")


def validate(value: str) -> bool:
    return PATTERN.match(value) is not None
