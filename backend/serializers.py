"""Database rows -> JSON serializers (strictly preserving all 47 endpoint response shapes
and security guarantees such as never exposing leaderUsername or password hashes).
"""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend import nlp_service
from backend.deps import AuthContext
from backend.models import (BugReport, CollaborationAccount, CollaborationMember,
                            DuplicateDetectionRun, DuplicateMatch, Notification,
                            Project, ProjectCategory, ProjectMember, User)


def iso(value):
    return value.isoformat(timespec="seconds") + "Z"


def bug_code(bug_id: int) -> str:
    return f"BUG-{bug_id:03d}"


def project_code(project_id: int) -> str:
    return f"PRJ-{project_id:03d}"


def _upload_url(value: str | None) -> str | None:
    if not value:
        return None
    return value if value.startswith("/") else f"/uploads/{value}"


def category_json(cat: ProjectCategory) -> dict:
    return {
        "key": cat.key,
        "name": cat.display_name,
        "description": cat.description,
        "reports": cat.historical_report_count,
        "verified_pairs": cat.verified_pair_count,
        "predicted_pairs": cat.predicted_pair_count,
        "relationship_type": cat.relationship_type,
        "has_descriptions": bool(cat.has_descriptions),
        "similarity_threshold": float(cat.similarity_threshold),
        "artifact_filename": cat.artifact_filename,
        "color": cat.color_theme,
    }


def user_json(user: User) -> dict:
    return {
        "user_id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "email": user.email,
        "account_type": user.account_type,
        "email_verified": bool(user.email_verified),
        "role": user.role or "Developer",
        "about_me": user.about if user.about is not None else "",
        "profile_picture_url": _upload_url(user.avatar_url),
    }


def collab_member_json(member: CollaborationMember) -> dict:
    return {
        "id": member.id,
        "name": member.name,
        "email": member.email or "",
        "role": member.role or "Member",
        "isLeader": bool(member.is_leader),
        "emailVerified": bool(member.email_verified),
        "verifiedAt": iso(member.verified_at) if member.verified_at else None,
    }


def collab_profile_json(
    collab: CollaborationAccount,
    *,
    is_team_leader: bool,
    active_member_email: str | None = None,
) -> dict:
    """Serialize Collaboration Account profile.

    SECURITY: leader_username, leader_password, and shared_password are NEVER included.
    """
    leader_name = collab.leader.full_name if collab.leader else ""
    return {
        "id": collab.id,
        "accountType": "collaboration",
        "teamName": collab.team_name or "",
        "teamTitle": collab.title or "",
        "teamDescription": collab.description or "",
        "teamPicture": _upload_url(collab.team_picture) or "",
        "leaderName": leader_name,
        "sharedUsername": collab.shared_username,
        "isTeamLeader": bool(is_team_leader),
        "activeMemberEmail": active_member_email,
        "members": [collab_member_json(m) for m in collab.members],
    }


def auth_me_json(ctx: AuthContext) -> dict:
    if ctx.collaboration is not None:
        return collab_profile_json(
            ctx.collaboration,
            is_team_leader=ctx.is_team_leader,
            active_member_email=ctx.active_member_email,
        )
    if ctx.user is None:
        raise ValueError("Authenticated context missing user record.")
    return {
        **user_json(ctx.user),
        "accountType": "single",
        "isTeamLeader": False,
    }


def project_json(db: Session, project: Project, ctx: AuthContext) -> dict:
    def count(model):
        return db.scalar(
            select(func.count()).select_from(model).where(model.project_id == project.id)
        )

    is_owner = (
        ctx.is_team_leader
        if ctx.collaboration is not None
        else project.owner_user_id == ctx.actor_user_id
    )
    code = project.project_code or project_code(project.id)
    return {
        "project_id": project.id,
        "id": code,
        "project_code": code,
        "project_name": project.name,
        "name": project.name,
        "category": project.category_display,
        "description": project.description,
        "owner": {"user_id": project.owner_user_id, "full_name": project.owner.full_name},
        "is_owner": is_owner,
        "member_count": count(ProjectMember),
        "bug_count": count(BugReport),
        "created_at": iso(project.created_at),
    }


def bug_row(bug: BugReport) -> dict:
    code = bug.report_code or bug_code(bug.id)
    return {
        "bug_id": bug.id,
        "report_id": code,
        "summary": bug.summary,
        "project_id": bug.project_id,
        "project_name": bug.project.name,
        "category": bug.project.category_display,
        "status": bug.status,
        "submitted_at": iso(bug.created_at),
        "submitted_by_name": bug.submitted_by_name or (bug.submitter.full_name if bug.submitter else "User"),
        "submitted_by_email": bug.submitted_by_member_email or (bug.submitter.email if bug.submitter else None),
    }


def duplicate_pair_json(match: DuplicateMatch, bug_a: BugReport, bug_b: BugReport) -> dict:
    score = float(match.similarity_score)
    return {
        "pairId": match.id,
        "similarity": int(round(score * 100)),
        "similarityScore": round(score, 4),
        "isPossibleDuplicate": bool(match.is_possible_duplicate),
        "pairSource": match.pair_source,
        "bugA": {
            "bugId": bug_a.id,
            "id": bug_a.report_code or bug_code(bug_a.id),
            "title": bug_a.summary,
            "project": bug_a.project.name,
            "category": bug_a.project.category_display,
        },
        "bugB": {
            "bugId": bug_b.id,
            "id": bug_b.report_code or bug_code(bug_b.id),
            "title": bug_b.summary,
            "project": bug_b.project.name,
            "category": bug_b.project.category_display,
        },
    }


def bug_detail(db: Session, bug: BugReport, ctx: AuthContext) -> dict:
    rows = db.execute(
        select(DuplicateMatch, BugReport)
        .join(DuplicateDetectionRun, DuplicateDetectionRun.id == DuplicateMatch.run_id)
        .join(BugReport, BugReport.id == DuplicateMatch.matched_bug_id)
        .where(
            DuplicateDetectionRun.is_latest.is_(True),
            DuplicateMatch.query_bug_id == bug.id,
            BugReport.project_id == bug.project_id,
        )
        .order_by(DuplicateMatch.similarity_score.desc(), BugReport.id)
    ).all()
    matches = [
        {
            "bug_id": other.id,
            "report_id": other.report_code or bug_code(other.id),
            "summary": other.summary,
            "project_name": other.project.name,
            "category": other.project.category_display,
            "similarity_score": round(float(match.similarity_score), 4),
            "similarity_percent": round(float(match.similarity_score) * 100, 1),
            "is_possible_duplicate": bool(match.is_possible_duplicate),
        }
        for match, other in rows
    ]
    pairs = [duplicate_pair_json(match, bug, other) for match, other in rows]
    threshold = nlp_service.get_threshold_for_category(bug.category_key)
    message = {
        "Duplicate": "Possible duplicate reports found.",
        "New": "No strong match found.",
        "Pending": "Duplicate check has not been completed.",
    }.get(bug.status, "Duplicate check has not been completed.")
    can_edit = (
        ctx.is_team_leader
        or (ctx.user is not None and ctx.user.id in (bug.submitted_by_user_id, bug.project.owner_user_id))
        or (
            ctx.active_member_email is not None
            and bug.submitted_by_member_email == ctx.active_member_email.lower()
        )
    )
    return {
        **bug_row(bug),
        "description": bug.description,
        "updated_at": iso(bug.updated_at),
        "submitted_by": {
            "user_id": bug.submitted_by_user_id,
            "full_name": bug.submitted_by_name or (bug.submitter.full_name if bug.submitter else "User"),
            "email": bug.submitted_by_member_email or (bug.submitter.email if bug.submitter else None),
        },
        "can_edit": can_edit,
        "duplicate_found": bug.status == "Duplicate",
        "duplicate_pairs": pairs,
        "detection": {
            "status": bug.status,
            "threshold": threshold,
            "top_k": nlp_service.get_detector().config.get("top_k", 5),
            "message": message,
            "matches": matches,
        },
    }


def notification_json(n: Notification) -> dict:
    return {
        "id": n.id,
        "type": n.type,
        "title": n.title,
        "body": n.body,
        "linkPath": n.link_path,
        "isRead": bool(n.is_read),
        "createdAt": iso(n.created_at),
    }
