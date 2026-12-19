"""Name normalisation, shared with ingestion (which imports this module)."""

import re
import unicodedata

_SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "v"}


def normalize(name: str) -> str:
    """Lowercase, no accents or punctuation, single spaces, single-letter initials joined.

    "T.J. Watt", "TJ Watt" and "T. J. Watt" all give "tj watt".
    """
    s = unicodedata.normalize("NFKD", name)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"['’`]", "", s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)  # "." and "-" become spaces
    out: list[str] = []
    run = ""
    for tok in s.split():
        if len(tok) == 1 and tok.isalpha():
            run += tok
            continue
        if run:
            out.append(run)
            run = ""
        out.append(tok)
    if run:
        out.append(run)
    return " ".join(out)


def strip_suffix(normalized: str) -> str:
    parts = normalized.split()
    return " ".join(parts[:-1]) if len(parts) > 2 and parts[-1] in _SUFFIXES else normalized
