"""Adapter between the database and the existing NLP module (src/ is not modified).

Project isolation: candidates are ALWAYS selected by project_id. The category only
chooses which fitted TF-IDF vectorizer (of the 7 supported datasets) is used.
"""
import logging
import threading

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.models import BugReport, DuplicateMatch
from src.detection import STATUS_POSSIBLE_DUPLICATE, DuplicateDetector
from src.detection.duplicate_detector import get_threshold

log = logging.getLogger("bugsense.nlp")

lock = threading.RLock()
_detector: DuplicateDetector | None = None


def get_detector() -> DuplicateDetector:
    global _detector
    if _detector is None:
        _detector = DuplicateDetector()
    return _detector


def set_detector(detector: DuplicateDetector) -> None:
    global _detector
    _detector = detector


def get_threshold_for_category(category: str) -> float:
    try:
        return float(get_threshold(get_detector().config, category))
    except Exception:
        return 0.50


def run_detection(db: Session, bug: BugReport, include_later: bool = False) -> None:
    """(Re)compute the stored matches of one report. The caller holds `lock` and commits.

    include_later=False: compare with previously submitted reports only (new report).
    include_later=True:  compare with all other reports of the project (edited report).
    """
    db.flush()
    db.execute(delete(DuplicateMatch).where(DuplicateMatch.new_bug_id == bug.bug_id))

    query = select(BugReport.bug_id, BugReport.summary, BugReport.description).where(
        BugReport.project_id == bug.project_id, BugReport.bug_id != bug.bug_id
    )
    if not include_later:
        query = query.where(BugReport.bug_id < bug.bug_id)
    candidates = [dict(row._mapping) for row in db.execute(query.order_by(BugReport.bug_id))]

    try:
        result = get_detector().detect(
            {"summary": bug.summary, "description": bug.description or ""},
            candidates,
            bug.project.category,
            exclude_bug_id=bug.bug_id,
        )
    except Exception:
        log.exception("Duplicate detection failed for bug %s", bug.bug_id)
        bug.detection_status = "Pending"
        return

    db.add_all(
        DuplicateMatch(
            new_bug_id=bug.bug_id,
            matched_bug_id=m.bug_id,
            similarity_score=min(float(m.similarity_score), 1.0),
            is_possible_duplicate=m.is_possible_duplicate,
            pair_source="user_report",
        )
        for m in result.matches
    )
    bug.detection_status = "Duplicate" if result.status == STATUS_POSSIBLE_DUPLICATE else "New"


def refresh_dependents(db: Session, bug_id: int) -> None:
    """Re-check reports whose stored results point at an edited or moved report."""
    ids = db.scalars(
        select(DuplicateMatch.new_bug_id).where(DuplicateMatch.matched_bug_id == bug_id)
    ).all()
    for other_id in ids:
        other = db.get(BugReport, other_id)
        if other is not None:
            run_detection(db, other, include_later=other.updated_at > other.submitted_at)
