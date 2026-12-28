"""Adapter between the database and the existing NLP module (src/ is not modified).

Project isolation: candidates are ALWAYS selected by project_id. The category only
chooses which fitted TF-IDF vectorizer is used.
"""
import logging
import threading

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.models import BugReport, DuplicateMatch
from src.detection import STATUS_POSSIBLE_DUPLICATE, DuplicateDetector

log = logging.getLogger("bugsense.nlp")

# DuplicateDetector keeps a cache that is not thread-safe. Hold this lock around
# every "detect + commit", which also stops two simultaneous submissions from
# missing each other. (Run ONE server worker.)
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


def run_detection(db: Session, bug: BugReport, include_later: bool = False) -> None:
    """(Re)compute the stored matches of one report. The caller holds `lock` and commits.

    include_later=False: compare with previously submitted reports only (new report).
    include_later=True:  compare with all other reports of the project (edited report).
    """
    db.flush()
    db.execute(delete(DuplicateMatch).where(DuplicateMatch.new_bug_id == bug.bug_id))

    query = select(BugReport.bug_id, BugReport.summary, BugReport.description).where(
        BugReport.project_id == bug.project_id, BugReport.bug_id != bug.bug_id)
    if not include_later:
        query = query.where(BugReport.bug_id < bug.bug_id)
    candidates = [dict(row._mapping) for row in db.execute(query.order_by(BugReport.bug_id))]

    try:
        result = get_detector().detect(
            {"summary": bug.summary, "description": bug.description},
            candidates,
            bug.project.category,
            exclude_bug_id=bug.bug_id,
        )
    except Exception:
        # Never lose the user's report: keep it and mark detection as not done.
        log.exception("Duplicate detection failed for bug %s", bug.bug_id)
        bug.detection_status = "Pending"
        return

    db.add_all(DuplicateMatch(
        new_bug_id=bug.bug_id, matched_bug_id=m.bug_id,
        similarity_score=min(float(m.similarity_score), 1.0),
        is_possible_duplicate=m.is_possible_duplicate) for m in result.matches)
    bug.detection_status = "Duplicate" if result.status == STATUS_POSSIBLE_DUPLICATE else "New"


def refresh_dependents(db: Session, bug_id: int) -> None:
    """Re-check reports whose stored results point at an edited or moved report."""
    ids = db.scalars(select(DuplicateMatch.new_bug_id).where(
        DuplicateMatch.matched_bug_id == bug_id)).all()
    for other_id in ids:
        other = db.get(BugReport, other_id)
        run_detection(db, other, include_later=other.updated_at > other.submitted_at)
