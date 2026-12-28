"""Bug reports: submit (with duplicate check), list/search/filter, view, edit."""
import re
from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend import nlp_service
from backend.database import get_db
from backend.deps import current_user, require_member
from backend.models import BugReport, Project, ProjectMember, User, utcnow
from backend.schemas import BugIn, BugUpdateIn, Category
from backend.serializers import bug_detail, bug_row
from src.nlp.text_processor import preprocess_bug_report

router = APIRouter(prefix="/api", tags=["bug reports"])


class BugFilters:
    def __init__(
        self,
        from_date: date | None = None,
        to_date: date | None = None,
        project_name: str | None = None,
        category: Category | None = None,
        status: str | None = Query(None, pattern="^(New|Pending|Duplicate)$"),
        search: str | None = Query(None, max_length=200),
        tz_offset_minutes: int = Query(330, ge=-840, le=840),   # 330 = Sri Lanka
        page: int = Query(1, ge=1, le=1_000_000),
        page_size: int = Query(20, ge=1, le=100),
    ):
        self.__dict__.update({k: v for k, v in locals().items() if k != "self"})


def _list(db: Session, user: User, f: BugFilters, project_id: int | None) -> dict:
    query = (select(BugReport).join(Project, Project.project_id == BugReport.project_id)
             # only projects the user belongs to
             .join(ProjectMember, (ProjectMember.project_id == Project.project_id)
                   & (ProjectMember.user_id == user.user_id)))
    if project_id is not None:
        query = query.where(BugReport.project_id == project_id)
    offset = timedelta(minutes=f.tz_offset_minutes)
    if f.from_date and f.to_date and f.from_date > f.to_date:
        raise HTTPException(422, "From Date must be before To Date.")
    if f.from_date:
        query = query.where(BugReport.submitted_at >= datetime.combine(f.from_date, time.min) - offset)
    if f.to_date:
        query = query.where(BugReport.submitted_at <= datetime.combine(f.to_date, time.max) - offset)
    if f.project_name:
        query = query.where(func.lower(Project.project_name) == f.project_name.strip().lower())
    if f.category:
        query = query.where(Project.category == f.category)
    if f.status:
        query = query.where(BugReport.detection_status == f.status)
    if f.search and f.search.strip():
        term = f.search.strip()
        conditions = [BugReport.summary.icontains(term, autoescape=True),
                      BugReport.description.icontains(term, autoescape=True)]
        code = re.fullmatch(r"(?:BUG-?)?(\d{1,12})", term, re.IGNORECASE)
        if code:
            conditions.append(BugReport.bug_id == int(code.group(1)))
        query = query.where(or_(*conditions))

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    bugs = db.scalars(query.order_by(BugReport.submitted_at.desc(), BugReport.bug_id.desc())
                      .offset((f.page - 1) * f.page_size).limit(f.page_size)).all()
    return {"total": total, "page": f.page, "page_size": f.page_size, "items": [bug_row(b) for b in bugs]}


@router.get("/bugs")
def list_all(project_id: int | None = None, f: BugFilters = Depends(),
             user: User = Depends(current_user), db: Session = Depends(get_db)):
    if project_id is not None:
        require_member(db, project_id, user)
    return _list(db, user, f, project_id)


@router.get("/projects/{project_id}/bugs")
def list_for_project(project_id: int, f: BugFilters = Depends(),
                     user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_member(db, project_id, user)
    return _list(db, user, f, project_id)


def _load(db: Session, bug_id: int, user: User) -> BugReport:
    bug = db.get(BugReport, bug_id)
    if bug is None:
        raise HTTPException(404, "Bug report not found.")
    try:
        require_member(db, bug.project_id, user)
    except HTTPException:
        raise HTTPException(404, "Bug report not found.")
    return bug


def _check_text(summary: str, description: str) -> None:
    if not preprocess_bug_report(summary, description):
        raise HTTPException(422, "Summary and description must contain some words.")


@router.post("/bugs", status_code=201)
def submit(data: BugIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    project, _ = require_member(db, data.project_id, user)
    _check_text(data.summary, data.description)
    now = utcnow()
    with nlp_service.lock:
        bug = BugReport(project=project, submitted_by=user.user_id, summary=data.summary,
                        description=data.description, submitted_at=now, updated_at=now)
        db.add(bug)
        nlp_service.run_detection(db, bug)   # earlier reports of this project only
        db.commit()                          # report + matches saved in one transaction
    return bug_detail(db, bug, user)


@router.get("/bugs/{bug_id}")
def get_bug(bug_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return bug_detail(db, _load(db, bug_id, user), user)


@router.put("/bugs/{bug_id}")
def edit(bug_id: int, data: BugUpdateIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    with nlp_service.lock:
        bug = _load(db, bug_id, user)
        if user.user_id not in (bug.submitted_by, bug.project.owner_id):
            raise HTTPException(403, "Only the submitter or the project owner can edit this report.")

        summary = data.summary or bug.summary
        description = data.description or bug.description
        moved = data.project_id is not None and data.project_id != bug.project_id
        text_changed = summary != bug.summary or description != bug.description
        if not (moved or text_changed):
            return bug_detail(db, bug, user)
        _check_text(summary, description)

        if moved:
            destination, _ = require_member(db, data.project_id, user)
            bug.project = destination
        bug.summary, bug.description = summary, description
        bug.updated_at = max(utcnow(), bug.submitted_at + timedelta(microseconds=1))
        nlp_service.run_detection(db, bug, include_later=True)
        nlp_service.refresh_dependents(db, bug.bug_id)
        db.commit()
        return bug_detail(db, bug, user)


@router.post("/bugs/{bug_id}/recheck")
def recheck(bug_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Retry a report left as Pending (for example, the vectorizer files were missing)."""
    with nlp_service.lock:
        bug = _load(db, bug_id, user)
        nlp_service.run_detection(db, bug, include_later=bug.updated_at > bug.submitted_at)
        db.commit()
        return bug_detail(db, bug, user)
