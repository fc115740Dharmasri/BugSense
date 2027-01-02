"""Bug reports (submit + Member 1/2 duplicate detection, search/filter, view, edit)
and pairwise Duplicate Detection Results (/api/results, /api/bugs/{id}/results).
"""
import re
import secrets
from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, aliased

from backend import nlp_service
from backend.database import get_db
from backend.deps import (AuthContext, get_auth_context, require_member,
                          visible_project_ids_stmt)
from backend.models import (SUMMARY_ONLY_CATEGORIES, BugReport,
                            DuplicateDetectionRun, DuplicateMatch,
                            Notification, Project, utcnow)
from backend.schemas import BugIn, BugUpdateIn, normalize_category_display
from backend.serializers import (bug_code, bug_detail, bug_row,
                                 duplicate_pair_json)
from src.nlp.text_processor import preprocess_bug_report
from src.nlp.vectorizer import normalize_project_name

router = APIRouter(prefix="/api", tags=["bug reports & results"])


class BugFilters:
    def __init__(
        self,
        from_date: date | None = None,
        to_date: date | None = None,
        project_name: str | None = None,
        category: str | None = None,
        status: str | None = Query(None, pattern="^(New|Pending|Duplicate)$"),
        search: str | None = Query(None, max_length=200),
        tz_offset_minutes: int = Query(330, ge=-840, le=840),   # 330 = Sri Lanka
        page: int = Query(1, ge=1, le=1_000_000),
        page_size: int = Query(20, ge=1, le=100),
    ):
        self.__dict__.update({k: v for k, v in locals().items() if k != "self"})


def _list(db: Session, ctx: AuthContext, f: BugFilters, project_id: int | None) -> dict:
    query = (
        select(BugReport)
        .join(Project, Project.id == BugReport.project_id)
        .where(Project.id.in_(visible_project_ids_stmt(ctx)))
    )
    if project_id is not None:
        query = query.where(BugReport.project_id == project_id)
    offset = timedelta(minutes=f.tz_offset_minutes)
    if f.from_date and f.to_date and f.from_date > f.to_date:
        raise HTTPException(422, "From Date must be before To Date.")
    if f.from_date:
        query = query.where(BugReport.created_at >= datetime.combine(f.from_date, time.min) - offset)
    if f.to_date:
        query = query.where(BugReport.created_at <= datetime.combine(f.to_date, time.max) - offset)
    if f.project_name:
        query = query.where(func.lower(Project.name) == f.project_name.strip().lower())
    if f.category:
        try:
            normalized_cat = normalize_category_display(f.category)
            cat_key = normalize_project_name(normalized_cat)
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        query = query.where(Project.category_key == cat_key)
    if f.status:
        query = query.where(BugReport.status == f.status)
    if f.search and f.search.strip():
        term = f.search.strip()
        conditions = [
            BugReport.summary.icontains(term, autoescape=True),
            BugReport.description.icontains(term, autoescape=True),
            Project.name.icontains(term, autoescape=True),
        ]
        code = re.fullmatch(r"(?:BUG-?)?(\d{1,12})", term, re.IGNORECASE)
        if code:
            conditions.append(BugReport.id == int(code.group(1)))
        query = query.where(or_(*conditions))

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    bugs = db.scalars(
        query.order_by(BugReport.created_at.desc(), BugReport.id.desc())
        .offset((f.page - 1) * f.page_size)
        .limit(f.page_size)
    ).all()
    return {
        "total": total,
        "page": f.page,
        "page_size": f.page_size,
        "items": [bug_row(b) for b in bugs],
    }


@router.get("/bugs")
def list_all(
    project_id: int | None = None,
    f: BugFilters = Depends(),
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    if project_id is not None:
        require_member(db, project_id, ctx)
    return _list(db, ctx, f, project_id)


@router.get("/projects/{project_id}/bugs")
def list_for_project(
    project_id: int,
    f: BugFilters = Depends(),
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    require_member(db, project_id, ctx)
    return _list(db, ctx, f, project_id)


def _load(db: Session, bug_id: int, ctx: AuthContext) -> BugReport:
    bug = db.get(BugReport, bug_id)
    if bug is None:
        raise HTTPException(404, "Bug report not found.")
    try:
        require_member(db, bug.project_id, ctx)
    except HTTPException:
        raise HTTPException(404, "Bug report not found.")
    return bug


def _check_text(summary: str, description: str, category_display: str) -> None:
    if category_display not in SUMMARY_ONLY_CATEGORIES and not (description or "").strip():
        raise HTTPException(422, "Description is required for this project category.")
    if not preprocess_bug_report(summary, description or ""):
        raise HTTPException(422, "Summary and description must contain some words.")


@router.post("/bugs", status_code=201)
def submit(
    data: BugIn,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    project, _ = require_member(db, data.project_id, ctx)
    _check_text(data.summary, data.description, project.category_display)
    now = utcnow()
    with nlp_service.lock:
        bug = BugReport(
            report_code=f"TMP-{secrets.token_hex(6)}",
            project=project,
            category_key=project.category_key,
            submitted_by_user_id=ctx.actor_user_id,
            submitted_by_member_email=(
                ctx.active_member_email.lower() if ctx.active_member_email else None
            ),
            submitted_by_name=ctx.active_member_name or ctx.display_name,
            summary=data.summary,
            description=data.description or "",
            status="Pending",
            detection_status="pending",
            created_at=now,
            updated_at=now,
        )
        db.add(bug)
        db.flush()
        bug.report_code = bug_code(bug.id)
        nlp_service.run_detection(db, bug)
        if bug.status == "Duplicate":
            db.add(
                Notification(
                    user_id=None if ctx.collaboration else ctx.actor_user_id,
                    collaboration_id=(
                        ctx.collaboration.id if ctx.collaboration else None
                    ),
                    type="duplicate_found",
                    title=f"Possible duplicate detected for {bug.report_code}",
                    body=f"Report '{bug.summary}' in {project.name} ({project.category_display}) matched existing reports.",
                    link_path=f"/results?bugId={bug.id}",
                    created_at=now,
                )
            )
        db.commit()
    return bug_detail(db, bug, ctx)


@router.get("/bugs/{bug_id}")
def get_bug(
    bug_id: int,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    return bug_detail(db, _load(db, bug_id, ctx), ctx)


@router.put("/bugs/{bug_id}")
def edit(
    bug_id: int,
    data: BugUpdateIn,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    with nlp_service.lock:
        bug = _load(db, bug_id, ctx)
        can_edit = (
            ctx.is_team_leader
            or (ctx.user is not None and ctx.user.id in (bug.submitted_by_user_id, bug.project.owner_user_id))
            or (
                ctx.active_member_email is not None
                and bug.submitted_by_member_email == ctx.active_member_email.lower()
            )
        )
        if not can_edit:
            raise HTTPException(403, "Only the submitter or the project owner can edit this report.")

        summary = data.summary if data.summary is not None else bug.summary
        description = data.description if data.description is not None else bug.description
        moved = data.project_id is not None and data.project_id != bug.project_id
        text_changed = summary != bug.summary or description != bug.description
        if not (moved or text_changed):
            return bug_detail(db, bug, ctx)

        target_project = bug.project
        if moved:
            target_project, _ = require_member(db, data.project_id, ctx)
        _check_text(summary, description, target_project.category_display)

        if moved:
            bug.project = target_project
            bug.category_key = target_project.category_key
        bug.summary, bug.description = summary, description
        bug.updated_at = max(utcnow(), bug.created_at + timedelta(microseconds=1))
        nlp_service.run_detection(db, bug, include_later=True)
        nlp_service.refresh_dependents(db, bug.id)
        db.commit()
        return bug_detail(db, bug, ctx)


@router.post("/bugs/{bug_id}/recheck")
def recheck(
    bug_id: int,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    """Retry a report left as Pending (for example, if vectorizer files were missing)."""
    with nlp_service.lock:
        bug = _load(db, bug_id, ctx)
        nlp_service.run_detection(db, bug, include_later=bug.updated_at > bug.created_at)
        db.commit()
        return bug_detail(db, bug, ctx)


# --------------------------------------------------------------------------- #
# Duplicate Detection Results (Grouped Duplicate Pairs for Results.jsx)
# --------------------------------------------------------------------------- #
@router.get("/bugs/{bug_id}/results")
def get_bug_results(
    bug_id: int,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    bug = _load(db, bug_id, ctx)
    detail = bug_detail(db, bug, ctx)
    return {
        "bug_id": bug.id,
        "report_id": detail["report_id"],
        "project_name": detail["project_name"],
        "category": detail["category"],
        "status": detail["status"],
        "threshold": detail["detection"]["threshold"],
        "top_k": detail["detection"]["top_k"],
        "duplicateFound": detail["duplicate_found"],
        "duplicatePairs": detail["duplicate_pairs"],
        "report": detail,
    }


@router.get("/results")
def list_duplicate_results(
    bug_id: int | None = None,
    project_id: int | None = None,
    category: str | None = None,
    only_duplicates: bool = False,
    limit: int = Query(50, ge=1, le=200),
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    """Return grouped Duplicate Pairs (bugA + bugB) for Results.jsx.
    If bug_id is supplied, scopes strictly to that bug report's detection matches.
    """
    if bug_id is not None:
        return get_bug_results(bug_id, ctx=ctx, db=db)

    bug_a = aliased(BugReport)
    bug_b = aliased(BugReport)
    query = (
        select(DuplicateMatch, bug_a, bug_b)
        .join(DuplicateDetectionRun, DuplicateDetectionRun.id == DuplicateMatch.run_id)
        .join(bug_a, bug_a.id == DuplicateMatch.query_bug_id)
        .join(bug_b, bug_b.id == DuplicateMatch.matched_bug_id)
        .join(Project, Project.id == bug_a.project_id)
        .where(
            DuplicateDetectionRun.is_latest.is_(True),
            Project.id.in_(visible_project_ids_stmt(ctx)),
            bug_a.project_id == bug_b.project_id,
        )
    )
    if project_id is not None:
        require_member(db, project_id, ctx)
        query = query.where(bug_a.project_id == project_id)
    if category:
        try:
            normalized_cat = normalize_category_display(category)
            cat_key = normalize_project_name(normalized_cat)
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        query = query.where(Project.category_key == cat_key)
    if only_duplicates:
        query = query.where(DuplicateMatch.is_possible_duplicate.is_(True))

    rows = db.execute(
        query.order_by(DuplicateMatch.is_possible_duplicate.desc(), DuplicateMatch.similarity_score.desc())
        .limit(limit)
    ).all()

    pairs = [duplicate_pair_json(match, a, b) for match, a, b in rows]
    duplicate_found = any(p["isPossibleDuplicate"] for p in pairs)
    return {
        "duplicateFound": duplicate_found,
        "totalPairs": len(pairs),
        "duplicatePairs": pairs,
    }
