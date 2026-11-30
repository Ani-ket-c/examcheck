"""Professor-only roster and audit views."""

from typing import Annotated
from datetime import datetime, timedelta, timezone
import hashlib
import secrets

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.db.base import get_db
from app.models.models import AuditLog, PasswordResetToken, RevaluationRequest, Role, User, UserInvitation

router = APIRouter(prefix="/admin", tags=["administration"])


class InvitationCreate(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    full_name: str = Field(min_length=2, max_length=255)
    role: str = "ta"


@router.post("/invitations")
def create_invitation(
    body: InvitationCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    email = body.email.strip().lower()
    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        raise HTTPException(status_code=422, detail="Enter a valid email address")
    if body.role != Role.ta.value:
        raise HTTPException(status_code=422, detail="Professor invitations can create evaluator accounts only")
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account already uses this email")
    raw_token = secrets.token_urlsafe(32)
    invite = UserInvitation(token_hash=hashlib.sha256(raw_token.encode()).hexdigest(), email=email,
                            full_name=body.full_name.strip(), role=Role.ta,
                            expires_at=datetime.now(timezone.utc) + timedelta(days=3),
                            created_by=current_user.id)
    db.add(invite)
    db.flush()
    db.add(AuditLog(user_id=current_user.id, action="create_invitation", entity_type="user_invitation",
                    entity_id=invite.id, new_value={"email": email, "role": Role.ta.value}))
    db.commit()
    return {"invite_path": f"/invite/{raw_token}", "email": email, "expires_at": invite.expires_at}


@router.post("/users/{user_id}/password-reset-link")
def create_password_reset_link(
    user_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Account not found")
    raw_token = secrets.token_urlsafe(32)
    for old in db.query(PasswordResetToken).filter(PasswordResetToken.user_id == target.id,
                                                   PasswordResetToken.used_at.is_(None)).all():
        old.used_at = datetime.now(timezone.utc)
    reset = PasswordResetToken(token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
                               user_id=target.id, created_by=current_user.id,
                               expires_at=datetime.now(timezone.utc) + timedelta(hours=1))
    db.add(reset)
    db.flush()
    db.add(AuditLog(user_id=current_user.id, action="create_password_reset_link", entity_type="user",
                    entity_id=target.id))
    db.commit()
    return {"reset_path": f"/reset-password/{raw_token}", "username": target.username,
            "expires_at": reset.expires_at}


@router.get("/users")
def list_users(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    return [
        {"id": user.id, "username": user.username, "full_name": user.full_name,
         "email": user.email, "role": user.role.value, "created_at": user.created_at}
        for user in db.query(User).order_by(User.role, User.full_name).all()
    ]


@router.get("/audit")
def list_audit_events(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(250).all()
    users = {user.id: user for user in db.query(User).all()}
    return [
        {"id": row.id, "actor": users[row.user_id].full_name if row.user_id in users else "System",
         "action": row.action, "entity_type": row.entity_type, "entity_id": row.entity_id,
         "old_value": row.old_value, "new_value": row.new_value, "created_at": row.created_at}
        for row in rows
    ]


@router.get("/notifications")
def list_notifications(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor, Role.ta, Role.student))],
):
    """Return role-scoped updates derived from audited workflow activity."""
    role = current_user.role.value
    rows: list[dict] = []
    if role == Role.professor.value:
        for event in db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(30).all():
            actor = db.query(User).filter(User.id == event.user_id).first() if event.user_id else None
            rows.append({"id": event.id, "title": event.action.replace("_", " ").capitalize(),
                         "detail": f"{actor.full_name if actor else 'System'} · {event.entity_type}",
                         "created_at": event.created_at, "href": "/professor/audit"})
    elif role == Role.ta.value:
        for event in db.query(AuditLog).filter(AuditLog.action == "assign_booklet").order_by(AuditLog.created_at.desc()).limit(100).all():
            if (event.new_value or {}).get("assigned_to") == current_user.id:
                rows.append({"id": event.id, "title": "New booklet assignment", "detail": "An anonymised script was added to your queue.",
                             "created_at": event.created_at, "href": "/"})
        requests = db.query(RevaluationRequest).filter(RevaluationRequest.assigned_to == current_user.id).order_by(RevaluationRequest.updated_at.desc()).limit(20).all()
        rows.extend({"id": item.id, "title": "Revaluation review assigned", "detail": f"{item.booklet.anonymised_code} · {item.question.number}",
                     "created_at": item.updated_at, "href": "/ta/revaluation"} for item in requests)
    else:
        requests = db.query(RevaluationRequest).filter(RevaluationRequest.student_id == current_user.id).order_by(RevaluationRequest.updated_at.desc()).limit(30).all()
        rows.extend({"id": item.id, "title": f"Revaluation {item.status.value.replace('_', ' ')}",
                     "detail": f"{item.question.number} · {item.booklet.exam.title}" + (f" — {item.outcome}" if item.outcome else ""),
                     "created_at": item.updated_at, "href": f"/student/revaluation/{item.booklet.exam_id}"} for item in requests)
    return sorted(rows, key=lambda item: item["created_at"], reverse=True)[:30]
