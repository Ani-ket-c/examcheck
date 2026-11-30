from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.db.base import get_db
from app.models.models import AuditLog, RevaluationRequest, RevaluationStatus, Role, User

router = APIRouter(prefix="/revaluations", tags=["revaluations"])


class RevaluationUpdate(BaseModel):
    status: str
    assigned_to: str | None = None
    outcome: str = ""


@router.get("")
def list_revaluations(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    rows = db.query(RevaluationRequest).order_by(RevaluationRequest.created_at.desc()).all()
    return [{"id": r.id, "booklet_code": r.booklet.anonymised_code, "question_number": r.question.number, "reason": r.reason, "status": r.status.value, "assigned_to": r.assigned_to, "outcome": r.outcome} for r in rows]


@router.patch("/{request_id}")
def update_revaluation(
    request_id: str,
    body: RevaluationUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    request = db.query(RevaluationRequest).filter(RevaluationRequest.id == request_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="Revaluation request not found")
    if body.status not in {s.value for s in RevaluationStatus}:
        raise HTTPException(status_code=422, detail="Invalid revaluation status")
    allowed = {
        RevaluationStatus.submitted: {RevaluationStatus.under_review},
        RevaluationStatus.under_review: {RevaluationStatus.completed},
        RevaluationStatus.completed: set(),
    }
    if RevaluationStatus(body.status) not in allowed[request.status]:
        raise HTTPException(status_code=409, detail="This revaluation request cannot move to that status")
    if body.status == RevaluationStatus.under_review.value:
        evaluator = db.query(User).filter(User.id == body.assigned_to, User.role == Role.ta).first()
        if not evaluator:
            raise HTTPException(status_code=400, detail="Assign the request to an evaluator")
        request.assigned_to = evaluator.id
    if body.status == RevaluationStatus.completed.value and len(body.outcome.strip()) < 5:
        raise HTTPException(status_code=422, detail="Add a short outcome before completing the request")
    old_status = request.status.value
    request.status = RevaluationStatus(body.status)
    request.outcome = body.outcome
    if request.status == RevaluationStatus.completed:
        request.resolved_by = current_user.id
    db.add(AuditLog(user_id=current_user.id, action="update_revaluation", entity_type="revaluation", entity_id=request.id, old_value={"status": old_status}, new_value={"status": body.status, "assigned_to": request.assigned_to}))
    db.commit()
    return {"id": request.id, "status": request.status.value}


class RevaluationOutcome(BaseModel):
    outcome: str


@router.get("/assigned")
def list_assigned_revaluations(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.ta))],
):
    rows = db.query(RevaluationRequest).filter(
        RevaluationRequest.assigned_to == current_user.id,
        RevaluationRequest.status == RevaluationStatus.under_review,
    ).order_by(RevaluationRequest.created_at.asc()).all()
    return [{"id": r.id, "booklet_id": r.booklet_id, "booklet_code": r.booklet.anonymised_code, "question_number": r.question.number, "reason": r.reason} for r in rows]


@router.post("/assigned/{request_id}/resolve")
def resolve_assigned_revaluation(
    request_id: str,
    body: RevaluationOutcome,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.ta))],
):
    request = db.query(RevaluationRequest).filter(
        RevaluationRequest.id == request_id,
        RevaluationRequest.assigned_to == current_user.id,
        RevaluationRequest.status == RevaluationStatus.under_review,
    ).first()
    if not request:
        raise HTTPException(status_code=404, detail="Assigned revaluation not found")
    if len(body.outcome.strip()) < 5:
        raise HTTPException(status_code=422, detail="Add a short outcome before submitting")
    request.outcome = body.outcome.strip()
    request.status = RevaluationStatus.completed
    request.resolved_by = current_user.id
    db.add(AuditLog(user_id=current_user.id, action="resolve_revaluation", entity_type="revaluation", entity_id=request.id, new_value={"status": request.status.value}))
    db.commit()
    return {"id": request.id, "status": request.status.value}
