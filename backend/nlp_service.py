"""Adapter between the database and the existing NLP module (src/ is not modified).

Project isolation: candidates are ALWAYS selected by project_id. The category only
chooses which fitted TF-IDF vectorizer (of the 7 supported datasets) is used.
Persists audit records in duplicate_detection_runs and top-K pairs in duplicate_matches.
"""
import logging
import threading

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from backend.models import (BugReport, DuplicateDetectionRun, DuplicateMatch,
                            utcnow)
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
    db.execute(
        update(DuplicateDetectionRun)
        .where(
            DuplicateDetectionRun.bug_report_id == bug.id,
            DuplicateDetectionRun.is_latest.is_(True),
        )
        .values(is_latest=False)
    )

    query = select(BugReport.id, BugReport.summary, BugReport.description).where(
        BugReport.project_id == bug.project_id, BugReport.id != bug.id
    )
    if not include_later:
        query = query.where(BugReport.id < bug.id)
    candidates = [
        {"bug_id": row.id, "summary": row.summary, "description": row.description}
        for row in db.execute(query.order_by(BugReport.id))
    ]

    try:
        result = get_detector().detect(
            {"summary": bug.summary, "description": bug.description or ""},
            candidates,
            bug.category_key,
            exclude_bug_id=bug.id,
        )
    except Exception:
        log.exception("Duplicate detection failed for bug %s", bug.id)
        bug.status = "Pending"
        bug.detection_status = "pending"
        bug.top_similarity_score = None
        return

    top_score = min(max(round(float(result.top_score), 4), 0.0), 1.0)
    run = DuplicateDetectionRun(
        bug_report_id=bug.id,
        category_key=bug.category_key,
        status=result.status,
        threshold_used=min(max(round(float(result.threshold), 4), 0.0), 1.0),
        top_k=int(result.top_k),
        num_candidates=int(result.num_candidates),
        top_score=top_score,
        is_latest=True,
        created_at=utcnow(),
    )
    db.add(run)
    db.flush()

    for rank, m in enumerate(result.matches, start=1):
        clamped = min(max(round(float(m.similarity_score), 4), 0.0001), 1.0)
        percent = min(100, max(0, int(round(float(m.similarity_score) * 100))))
        db.add(
            DuplicateMatch(
                run_id=run.id,
                query_bug_id=bug.id,
                matched_bug_id=m.bug_id,
                category_key=bug.category_key,
                similarity_score=clamped,
                similarity_percent=percent,
                rank_position=rank,
                is_possible_duplicate=bool(m.is_possible_duplicate),
                pair_source="user_report",
                created_at=utcnow(),
            )
        )

    bug.status = "Duplicate" if result.status == STATUS_POSSIBLE_DUPLICATE else "New"
    bug.detection_status = result.status
    bug.top_similarity_score = top_score if result.matches else None


def refresh_dependents(db: Session, bug_id: int) -> None:
    """Re-check reports whose latest stored results point at an edited or moved report."""
    ids = db.scalars(
        select(DuplicateMatch.query_bug_id)
        .join(DuplicateDetectionRun, DuplicateDetectionRun.id == DuplicateMatch.run_id)
        .where(
            DuplicateDetectionRun.is_latest.is_(True),
            DuplicateMatch.matched_bug_id == bug_id,
        )
        .distinct()
    ).all()
    for other_id in ids:
        other = db.get(BugReport, other_id)
        if other is not None:
            run_detection(db, other, include_later=other.updated_at > other.created_at)
