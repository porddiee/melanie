from pathlib import Path
from typing import Optional

PSGC_COUNTRY_CODE = "0000000000"
PSGC_COUNTRY_NAME = "Philippines"
PSGC_DATA_DIR = Path(__file__).resolve().parent.parent / "datasets" / "psgc"


def normalize_psgc_code(raw: object) -> str:
    """Normalize a PSGC identifier to a 10-digit zero-padded string."""
    if raw is None:
        return ""
    cleaned = str(raw).strip()
    if cleaned.endswith(".0"):
        cleaned = cleaned[:-2]
    digits = "".join(ch for ch in cleaned if ch.isdigit())
    if not digits:
        return ""
    return digits.zfill(10)


def parse_optional_float(raw: object) -> Optional[float]:
    """Safely parse a numeric string to float, returning None if blank/invalid."""
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None
