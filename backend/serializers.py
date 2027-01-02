"""Database rows -> JSON serializers (strictly preserving frontend conventions and
security guarantees such as never exposing leaderUsername or password hashes).
"""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend import nlp_service
from backend.deps import AuthContext
from backend.models import (BugReport, CollaborationAccount, CollaborationMember,
                            DuplicateMatch, Notification, Project,
                            ProjectCategory, ProjectMember, User)


def iso(value):
    return value.isoformat(timespec="seconds") + "Z"


def bug_code(bug_id: int) -> str:
    return f"BUG-{bug_id:03d}"


def project_code(project_id: int) -> str:
    return f"PRJ-{project_id:03d}"


def category_json(cat: ProjectCategory) -> dict:
    return {
        "key": cat.key,
        "name": cat.display_name,
        "description": cat.description,
        "reports": cat.historical_report_count,
        "verified_pairs": cat.historical_verified_pair_count,
        "predicted_pairs": cat.historical_predicted_pair_count,
        "relationship_type": cat.relationship_type,
        "has_descriptions": cat.has_descriptions,
        "similarity_threshold": cat.similarity_threshold,
        "artifact_filename": cat.artifact_filename,
        "color": cat.color_theme,
    }


def user_json(user: User) -> dict:
    profile = user.profile
    picture = profile.profile_picture if profile else None
    return {
        "user_id": user.user_id,
        "username": user.username,
        "full_name": user.full_name,
        "email": user.email,
        "account_type": user.account_type,
        "email_verified": bool(user.email_verified),
        "role": (profile.role if profile and profile.role else "Developer"),
        "about_me": (profile.about_me if profile and profile.about_me is not None else ""),
        "profile_picture_url": f"/uploads/{picture}" if picture else None,
    }


def collab_member_json(member: CollaborationMember) -> dict:
    return {
        "id": member.member_id,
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
        "id": collab.collaboration_id,
        "accountType": "collaboration",
        "teamName": collab.team_name or "",
        "teamTitle": collab.team_title or "",
        "teamDescription": collab.team_description or "",
        "teamPicture": f"/uploads/{collab.team_picture}" if collab.team_picture else "",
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
    assert ctx.user is not None
    return {
        **user_json(ctx.user),
        "accountType": "single",
        "isTeamLeader": False,
    }


def project_json(db: Session, project: Project, ctx: AuthContext) -> dict:
    def count(model):
        return db.scalar(
            select(func.count()).select_from(model).where(model.project_id == project.project_id)
        )

    is_owner = (
        ctx.is_team_leader
        if ctx.collaboration is not None
        else project.owner_id == ctx.actor_user_id
    )
    return {
        "project_id": project.project_id,
        "id": project_code(project.project_id),
        "project_code": project_code(project.project_id),
        "project_name": project.project_name,
        "name": project.project_name,
        "category": project.category,
        "description": project.description,
        "owner": {"user_id": project.owner_id, "full_name": project.owner.full_name},
        "is_owner": is_owner,
        "member_count": count(ProjectMember),
        "bug_count": count(BugReport),
        "created_at": iso(project.created_at),
    }


def bug_row(bug: BugReport) -> dict:
    return {
        "bug_id": bug.bug_id,
        "report_id": bug_code(bug.bug_id),
        "summary": bug.summary,
        "project_id": bug.project_id,
        "project_name": bug.project.project_name,
        "category": bug.project.category,
        "status": bug.detection_status,
        "submitted_at": iso(bug.submitted_at),
        "submitted_by_name": bug.submitted_by_name or (bug.submitter.full_name if bug.submitter else "User"),
        "submitted_by_email": bug.submitted_by_member_email or (bug.submitter.email if bug.submitter else None),
    }


def duplicate_pair_json(match: DuplicateMatch, bug_a: BugReport, bug_b: BugReport) -> dict:
    return {
        "pairId": match.match_id,
        "similarity": int(round(match.similarity_score * 100)),
        "similarityScore": round(match.similarity_score, 4),
        "isPossibleDuplicate": bool(match.is_possible_duplicate),
        "pairSource": match.pair_source,
        "bugA": {
            "bugId": bug_a.bug_id,
            "id": bug_code(bug_a.bug_id),
            "title": bug_a.summary,
            "project": bug_a.project.project_name,
            "category": bug_a.project.category,
        },
        "bugB": {
            "bugId": bug_b.bug_id,
            "id": bug_code(bug_b.bug_id),
            "title": bug_b.summary,
            "project": bug_b.project.project_name,
            "category": bug_b.project.category,
        },
    }


def bug_detail(db: Session, bug: BugReport, ctx: AuthContext) -> dict:
    rows = db.execute(
        select(DuplicateMatch, BugReport)
        .join(BugReport, BugReport.bug_id == DuplicateMatch.matched_bug_id)
        .where(DuplicateMatch.new_bug_id == bug.bug_id, BugReport.project_id == bug.project_id)
        .order_by(DuplicateMatch.similarity_score.desc(), BugReport.bug_id)
    ).all()
    matches = [
        {
            "bug_id": other.bug_id,
            "report_id": bug_code(other.bug_id),
            "summary": other.summary,
            "project_name": other.project.project_name,
            "category": other.project.category,
            "similarity_score": round(match.similarity_score, 4),
            "similarity_percent": round(match.similarity_score * 100, 1),
            "is_possible_duplicate": bool(match.is_possible_duplicate),
        }
        for match, other in rows
    ]
    pairs = [duplicate_pair_json(match, bug, other) for match, other in rows]
    threshold = nlp_service.get_threshold_for_category(bug.project.category)
    message = {
        "Duplicate": "Possible duplicate reports found.",
        "New": "No strong match found.",
        "Pending": "Duplicate check has not been completed.",
    }[bug.detection_status]
    can_edit = (
        ctx.is_team_leader
        or (ctx.user is not None and ctx.user.user_id in (bug.submitted_by, bug.project.owner_id))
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
            "user_id": bug.submitted_by,
            "full_name": bug.submitted_by_name or bug.submitter.full_name,
            "email": bug.submitted_by_member_email or bug.submitter.email,
        },
        "can_edit": can_edit,
        "duplicate_found": bug.detection_status == "Duplicate",
        "duplicate_pairs": pairs,
        "detection": {
            "status": bug.detection_status,
            "threshold": threshold,
            "top_k": nlp_service.get_detector().config.get("top_k", 5),
            "message": message,
            "matches": matches,
        },
    }


def notification_json(n: Notification) -> dict:
    return {
        "id": n.notification_id,
        "type": n.type,
        "title": n.title,
        "body": n.body,
        "linkPath": n.link_path,
        "isRead": bool(n.is_read),
        "createdAt": iso(n.created_at),
    }
