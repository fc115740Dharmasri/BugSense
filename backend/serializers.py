"""Database rows -> JSON."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models import BugReport, DuplicateMatch, Project, ProjectMember, User


def iso(value):
    return value.isoformat(timespec="seconds") + "Z"


def bug_code(bug_id: int) -> str:
    return f"BUG-{bug_id:03d}"


def user_json(user: User) -> dict:
    profile = user.profile
    picture = profile.profile_picture if profile else None
    return {
        "user_id": user.user_id, "username": user.username, "full_name": user.full_name,
        "email": user.email,
        "role": profile.role if profile else None,
        "about_me": profile.about_me if profile else None,
        "profile_picture_url": f"/uploads/{picture}" if picture else None,
    }


def project_json(db: Session, project: Project, viewer: User) -> dict:
    def count(model):
        return db.scalar(select(func.count()).select_from(model).where(model.project_id == project.project_id))

    return {
        "project_id": project.project_id, "project_code": f"PRJ-{project.project_id:03d}",
        "project_name": project.project_name, "category": project.category,
        "description": project.description,
        "owner": {"user_id": project.owner_id, "full_name": project.owner.full_name},
        "is_owner": project.owner_id == viewer.user_id,
        "member_count": count(ProjectMember), "bug_count": count(BugReport),
        "created_at": iso(project.created_at),
    }


def bug_row(bug: BugReport) -> dict:
    return {
        "bug_id": bug.bug_id, "report_id": bug_code(bug.bug_id), "summary": bug.summary,
        "project_id": bug.project_id, "project_name": bug.project.project_name,
        "category": bug.project.category, "status": bug.detection_status,
        "submitted_at": iso(bug.submitted_at),
    }


def bug_detail(db: Session, bug: BugReport, viewer: User) -> dict:
    rows = db.execute(
        select(DuplicateMatch, BugReport)
        .join(BugReport, BugReport.bug_id == DuplicateMatch.matched_bug_id)
        # second safety net for project isolation
        .where(DuplicateMatch.new_bug_id == bug.bug_id, BugReport.project_id == bug.project_id)
        .order_by(DuplicateMatch.similarity_score.desc(), BugReport.bug_id)
    ).all()
    matches = [{
        "bug_id": other.bug_id, "report_id": bug_code(other.bug_id), "summary": other.summary,
        "similarity_score": round(match.similarity_score, 4),
        "similarity_percent": round(match.similarity_score * 100, 1),
        "is_possible_duplicate": match.is_possible_duplicate,
    } for match, other in rows]
    message = {
        "Duplicate": "Possible duplicate reports found.",
        "New": "No strong match found.",
        "Pending": "Duplicate check has not been completed.",
    }[bug.detection_status]
    return {
        **bug_row(bug),
        "description": bug.description,
        "updated_at": iso(bug.updated_at),
        "submitted_by": {"user_id": bug.submitted_by, "full_name": bug.submitter.full_name},
        "can_edit": viewer.user_id in (bug.submitted_by, bug.project.owner_id),
        "detection": {"status": bug.detection_status, "message": message, "matches": matches},
    }
