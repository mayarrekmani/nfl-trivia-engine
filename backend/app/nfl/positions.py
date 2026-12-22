"""The one place a listed position becomes a position group (R310)."""

GROUPS = {
    "QB": ("QB",),
    "RB": ("RB", "FB"),
    "WR": ("WR",),
    "TE": ("TE",),
    "DL": ("DL", "DE", "DT", "NT"),
    "LB": ("LB", "OLB", "ILB", "MLB"),
    "DB": ("DB", "CB", "S", "SAF", "FS", "SS"),
}
_OF = {position: name for name, positions in GROUPS.items() for position in positions}


def group(position: str | None) -> str | None:
    """None for a position no squad slot knows (linemen, kickers, blanks)."""
    return _OF.get((position or "").strip().upper())
