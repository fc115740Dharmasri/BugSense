"""BugSense duplicate detection (Member 2)."""

from src.detection.duplicate_detector import (
    STATUS_NO_STRONG_MATCH,
    STATUS_POSSIBLE_DUPLICATE,
    DetectionResult,
    DuplicateDetector,
    Match,
    detect_duplicates,
    get_default_detector,
    load_config,
    rank_matches,
)

__all__ = [
    "STATUS_NO_STRONG_MATCH",
    "STATUS_POSSIBLE_DUPLICATE",
    "DetectionResult",
    "DuplicateDetector",
    "Match",
    "detect_duplicates",
    "get_default_detector",
    "load_config",
    "rank_matches",
]
