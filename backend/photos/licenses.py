"""Only free licences are recorded; anything else (fair use, unknown, non-commercial) is refused."""

import re

FREE = re.compile(
    r"^(cc[ -]?by(?:[ -]sa)?(?:[ -]\d(?:\.\d)?)?(?: [a-z]{2,3})?|cc0(?:[ -]1\.0)?|"
    r"public domain.*|pd[ -].*|cc[ -]zero)$",
    re.I,
)
NOT_FREE = re.compile(r"\b(nc|nd|non-?commercial|fair use|all rights|unknown)\b", re.I)


def is_free(name: str) -> bool:
    n = (name or "").strip()
    return bool(n) and not NOT_FREE.search(n) and bool(FREE.match(n))
