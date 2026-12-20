"""Text preprocessing utilities for BugSense bug reports.

Provides consistent, non-destructive cleaning and normalization for both
historical bug report corpora and newly submitted reports while preserving
technical tokens such as error codes, version numbers, and file names.
"""

from __future__ import annotations

import math
import re
from typing import Iterable, List, Optional, Any

# Collapse internal apostrophes in contractions (e.g., "doesn't" -> "doesnt")
_APOSTROPHE_RE = re.compile(r"(?<=\w)['’](?=\w)")

# Keep word characters (letters, digits, underscore) plus '.' and '-' inside tokens.
# Everything else (whitespace, slashes, brackets, quotes, punctuation) becomes space.
_NON_TOKEN_CHARS_RE = re.compile(r"[^\w.\-]+")

# Collapse consecutive whitespace into a single space.
_WHITESPACE_RE = re.compile(r"\s+")

_EDGE_PUNCT_CHARS = "._-"


def _safe_to_str(value: Any) -> str:
    """Convert missing/null/non-string values safely to a stripped string."""
    if value is None:
        return ""
    if isinstance(value, float) and math.isnan(value):
        return ""
    # Handle numpy NaN / pandas NA / NaT without making pandas a hard requirement
    try:
        is_na = value != value
        if isinstance(is_na, bool) and is_na:
            return ""
    except Exception:
        pass
    # Handle pandas.NA specifically (pd.NA != pd.NA returns pd.NA, not bool)
    if type(value).__name__ in {"NAType", "NaTType"}:
        return ""
    return str(value).strip()


def combine_summary_and_description(
    summary: Optional[Any],
    description: Optional[Any],
) -> str:
    """Combine a bug report's summary and description into one text document."""
    summary_text = _safe_to_str(summary)
    description_text = _safe_to_str(description)

    if summary_text and description_text:
        return f"{summary_text} {description_text}"
    return summary_text or description_text


def clean_text(text: Optional[Any]) -> str:
    """Normalize and carefully clean bug report text.

    Steps:
    1. Safely coerce missing/null input to an empty string.
    2. Convert text to lowercase.
    3. Remove unnecessary symbols and punctuation while keeping technical
       characters inside tokens (e.g., version numbers like ``1.89.0``,
       file names like ``app.py``, error codes like ``err_connection_refused``).
    4. Strip stray leading/trailing ``.``, ``_``, and ``-`` from tokens.
    5. Normalize all whitespace to single spaces.
    """
    raw = _safe_to_str(text)
    if not raw:
        return ""

    lowered = raw.lower()
    no_contraction_apostrophe = _APOSTROPHE_RE.sub("", lowered)
    spaced = _NON_TOKEN_CHARS_RE.sub(" ", no_contraction_apostrophe)

    cleaned_tokens = []
    for token in spaced.split():
        stripped = token.strip(_EDGE_PUNCT_CHARS)
        if stripped:
            cleaned_tokens.append(stripped)

    return _WHITESPACE_RE.sub(" ", " ".join(cleaned_tokens)).strip()


def preprocess_bug_report(
    summary: Optional[Any],
    description: Optional[Any],
) -> str:
    """Combine and clean a single bug report's summary and description."""
    combined = combine_summary_and_description(summary, description)
    return clean_text(combined)


def preprocess_reports(
    summaries: Iterable[Optional[Any]],
    descriptions: Iterable[Optional[Any]],
) -> List[str]:
    """Preprocess parallel sequences of bug summaries and descriptions."""
    summary_list = list(summaries)
    description_list = list(descriptions)
    if len(summary_list) != len(description_list):
        raise ValueError(
            "summaries and descriptions must have the same length "
            f"(got {len(summary_list)} and {len(description_list)})."
        )
    return [
        preprocess_bug_report(summary, description)
        for summary, description in zip(summary_list, description_list)
    ]
