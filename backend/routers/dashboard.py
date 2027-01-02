"""Dashboard summary, Topbar global search, and Notifications."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.deps import AuthContext, get_auth_context, visible_project_ids_stmt
from backend.models import BugReport, Notification, Project, ProjectCategory
from backend.routers.categories import seed_categories
from backend.serializers import bug_row, iso, notification_json, project_json

router = APIRouter(prefix="/api", tags=["dashboard & chrome"])


@router.get("/dashboard")
def dashboard(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    seed_categories(db)
    mine = visible_project_ids_stmt(ctx)
    projects = db.scalars(
        select(Project).where(Project.id.in_(mine)).order_by(Project.id.desc())
    ).all()
    counts = dict(
        db.execute(
            select(BugReport.status, func.count())
            .where(BugReport.project_id.in_(mine))
            .group_by(BugReport.status)
        ).all()
    )
    recent = db.scalars(
        select(BugReport)
        .where(BugReport.project_id.in_(mine))
        .order_by(BugReport.updated_at.desc(), BugReport.id.desc())
        .limit(10)
    ).all()
    total_categories = db.scalar(select(func.count()).select_from(ProjectCategory)) or 7
    return {
        "welcome": f"Welcome, {ctx.display_name}",
        "total_projects": len(projects),
        "total_bug_reports": sum(counts.values()),
        "duplicate_reports": counts.get("Duplicate", 0),
        "total_project_categories": total_categories,
        "projects": [project_json(db, p, ctx) for p in projects],
        "recent_activity": [
            {
                **bug_row(b),
                "updated_at": iso(b.updated_at),
                "action": "updated" if b.updated_at > b.created_at else "submitted",
                "by": b.submitted_by_name or (b.submitter.full_name if b.submitter else "User"),
            }
            for b in recent
        ],
    }


@router.get("/search")
def global_search(
    q: str = Query("", max_length=200),
    limit: int = Query(8, ge=1, le=25),
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    term = q.strip()
    if not term:
        return {"projects": [], "reports": []}
    mine = visible_project_ids_stmt(ctx)
    projects = db.scalars(
        select(Project)
        .join(ProjectCategory, ProjectCategory.key == Project.category_key)
        .where(
            Project.id.in_(mine),
            or_(
                Project.name.icontains(term, autoescape=True),
                ProjectCategory.display_name.icontains(term, autoescape=True),
                Project.category_key.icontains(term, autoescape=True),
            ),
        )
        .order_by(Project.id.desc())
        .limit(limit)
    ).all()
    reports = db.scalars(
        select(BugReport)
        .join(Project, Project.id == BugReport.project_id)
        .where(
            BugReport.project_id.in_(mine),
            or_(
                BugReport.summary.icontains(term, autoescape=True),
                BugReport.description.icontains(term, autoescape=True),
                Project.name.icontains(term, autoescape=True),
            ),
        )
        .order_by(BugReport.created_at.desc())
        .limit(limit)
    ).all()
    return {
        "projects": [project_json(db, p, ctx) for p in projects],
        "reports": [bug_row(r) for r in reports],
    }


@router.get("/notifications")
def list_notifications(
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    if ctx.collaboration is not None:
        stmt = select(Notification).where(
            Notification.collaboration_id == ctx.collaboration.id
        )
    else:
        stmt = select(Notification).where(Notification.user_id == ctx.actor_user_id)
    rows = db.scalars(stmt.order_by(Notification.created_at.desc()).limit(25)).all()
    unread = sum(1 for n in rows if not n.is_read)
    return {"unreadCount": unread, "items": [notification_json(n) for n in rows]}


@router.patch("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    notif = db.get(Notification, notification_id)
    if notif is None:
        raise HTTPException(404, "Notification not found.")
    allowed = (
        (ctx.collaboration is not None and notif.collaboration_id == ctx.collaboration.id)
        or (ctx.collaboration is None and notif.user_id == ctx.actor_user_id)
    )
    if not allowed:
        raise HTTPException(404, "Notification not found.")
    notif.is_read = True
    db.commit()
    return notification_json(notif)
