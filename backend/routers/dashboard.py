from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.deps import current_user
from backend.models import BugReport, Project, ProjectMember, User
from backend.serializers import bug_row, iso, project_json

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("")
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    mine = select(ProjectMember.project_id).where(ProjectMember.user_id == user.user_id)
    projects = db.scalars(select(Project).where(Project.project_id.in_(mine))
                          .order_by(Project.project_id.desc())).all()
    counts = dict(db.execute(select(BugReport.detection_status, func.count())
                             .where(BugReport.project_id.in_(mine))
                             .group_by(BugReport.detection_status)).all())
    recent = db.scalars(select(BugReport).where(BugReport.project_id.in_(mine))
                        .order_by(BugReport.updated_at.desc()).limit(10)).all()
    return {
        "welcome": f"Welcome, {user.full_name}",
        "total_projects": len(projects),
        "total_bug_reports": sum(counts.values()),
        "duplicate_reports": counts.get("Duplicate", 0),
        "projects": [project_json(db, p, user) for p in projects],
        "recent_activity": [{**bug_row(b), "updated_at": iso(b.updated_at),
                             "action": "updated" if b.updated_at > b.submitted_at else "submitted",
                             "by": b.submitter.full_name} for b in recent],
    }
