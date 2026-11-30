"""Student router: READ-ONLY view of own graded script and final human marks.
Never sees LLM output or other students' papers.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from datetime import datetime, timezone
from sqlalchemy.orm import Session
import fitz

from app.api.deps import get_current_user, require_role
from app.db.base import get_db
from app.models.models import (
    Booklet,
    BookletStatus,
    HumanEvaluation,
    Exam,
    Page,
    Question,
    Region,
    Role,
    User,
    RevaluationRequest,
    RevaluationStatus,
    AuditLog,
)
from app.utils.marks_to_words import marks_to_words

router = APIRouter(prefix="/students", tags=["students"])


class RevaluationCreate(BaseModel):
    question_id: str
    reason: str = Field(min_length=10, max_length=2000)


@router.post("/booklets/{booklet_id}/revaluations")
def request_revaluation(
    booklet_id: str,
    body: RevaluationCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.student))],
):
    booklet = db.query(Booklet).filter(Booklet.id == booklet_id, Booklet.student_id == current_user.id).first()
    if not booklet or not booklet.exam.results_published:
        raise HTTPException(status_code=404, detail="Published result not found")
    deadline = booklet.exam.revaluation_deadline
    if deadline and datetime.now(timezone.utc).replace(tzinfo=None) > deadline.replace(tzinfo=None):
        raise HTTPException(status_code=403, detail="The revaluation window has closed")
    question = db.query(Question).filter(Question.id == body.question_id, Question.exam_id == booklet.exam_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    duplicate = db.query(RevaluationRequest).filter(RevaluationRequest.booklet_id == booklet.id, RevaluationRequest.question_id == question.id).first()
    if duplicate:
        raise HTTPException(status_code=409, detail="A revaluation request for this question is already open")
    request = RevaluationRequest(booklet_id=booklet.id, student_id=current_user.id, question_id=question.id, reason=body.reason)
    db.add(request)
    db.flush()
    db.add(AuditLog(user_id=current_user.id, action="request_revaluation", entity_type="revaluation", entity_id=request.id, new_value={"question_id": question.id}))
    db.commit()
    db.refresh(request)
    return {"id": request.id, "status": request.status.value, "question_number": question.number}


@router.get("/revaluations")
def list_my_revaluations(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.student))],
):
    rows = db.query(RevaluationRequest).filter(RevaluationRequest.student_id == current_user.id).order_by(RevaluationRequest.created_at.desc()).all()
    return [{"id": r.id, "booklet_id": r.booklet_id, "question_number": r.question.number, "reason": r.reason, "status": r.status.value, "outcome": r.outcome} for r in rows]


@router.get("/my-results")
def get_my_results(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.student))],
):
    """List student's own booklets and final human awarded marks."""
    booklets = (
        db.query(Booklet)
        .join(Booklet.exam)
        .filter(
            Booklet.student_id == current_user.id,
            Booklet.status == BookletStatus.locked,
            Exam.results_published.is_(True),
        )
        .all()
    )

    results = []
    for b in booklets:
        evals = db.query(HumanEvaluation).filter(HumanEvaluation.booklet_id == b.id).all()
        total_awarded = sum(float(e.marks) for e in evals)

        results.append({
            "booklet_id": b.id,
            "exam_id": b.exam_id,
            "exam_title": b.exam.title if b.exam else "",
            "subject": b.exam.subject if b.exam else "",
            "status": b.status.value if hasattr(b.status, "value") else str(b.status),
            "total_awarded": total_awarded,
            "total_in_words": marks_to_words(total_awarded),
        })

    return results


@router.get("/my-exams")
def get_my_exam_statuses(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.student))],
):
    """List the student's own exam states without exposing marks before publication."""
    booklets = db.query(Booklet).join(Booklet.exam).filter(
        Booklet.student_id == current_user.id
    ).order_by(Booklet.created_at.desc()).all()
    statuses = []
    for booklet in booklets:
        published = bool(booklet.exam.results_published and booklet.status == BookletStatus.locked)
        raw_status = booklet.status.value if hasattr(booklet.status, "value") else str(booklet.status)
        statuses.append({
            "exam_id": booklet.exam_id,
            "exam_title": booklet.exam.title,
            "subject": booklet.exam.subject,
            "booklet_id": booklet.id,
            "status": "results_available" if published else "results_pending",
            "detail": "Results are available" if published else "Your results are being prepared",
            "results_published": published,
            "processing_state": raw_status if not published else "locked",
        })
    return statuses


@router.get("/booklets/{booklet_id}")
def get_student_annotated_script(
    booklet_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.student))],
):
    """View student's own annotated script.
    Returns: page images, active regions with human evaluator marks, and feedback.
    NEVER returns any LLM data.
    """
    booklet = (
        db.query(Booklet)
        .filter(Booklet.id == booklet_id, Booklet.student_id == current_user.id)
        .first()
    )
    if not booklet:
        raise HTTPException(status_code=404, detail="Booklet not found or access denied")
    if booklet.status != BookletStatus.locked or not booklet.exam.results_published:
        raise HTTPException(status_code=404, detail="Results are not available yet")

    pages = db.query(Page).filter(Page.booklet_id == booklet_id).order_by(Page.page_number).all()
    page_ids = [p.id for p in pages]
    regions = db.query(Region).filter(Region.page_id.in_(page_ids)).order_by(Region.position).all()
    questions = db.query(Question).filter(Question.exam_id == booklet.exam_id).order_by(Question.position).all()
    evals = {
        e.question_id: e
        for e in db.query(HumanEvaluation).filter(HumanEvaluation.booklet_id == booklet_id).all()
    }

    # Total awarded
    total_awarded = sum(float(e.marks) for e in evals.values())

    q_data = []
    for q in questions:
        ev = evals.get(q.id)
        q_data.append({
            "question_id": q.id,
            "number": q.number,
            "text": q.text,
            "max_marks": q.max_marks,
            "awarded_marks": float(ev.marks) if ev else 0.0,
            "comment": ev.comment if ev else "",
            "not_attempted": ev.not_attempted if ev else False,
        })

    return {
        "booklet_id": booklet.id,
        "exam_title": booklet.exam.title if booklet.exam else "",
        "total_awarded": total_awarded,
        "total_in_words": marks_to_words(total_awarded),
        "questions": q_data,
        "pages": [
            {
                "id": p.id,
                "page_number": p.page_number,
                "image_path": f"/api/grading/pages/{p.id}/image",
                "width": p.width,
                "height": p.height,
                "page_role": p.page_role.value if hasattr(p.page_role, "value") else str(p.page_role),
            }
            for p in pages
        ],
        "regions": [
            {
                "id": r.id,
                "page_id": r.page_id,
                "question_id": r.question_id,
                "question_label": r.question_label,
                "bbox_x": r.bbox_x,
                "bbox_y": r.bbox_y,
                "bbox_w": r.bbox_w,
                "bbox_h": r.bbox_h,
                "status": r.status.value if hasattr(r.status, "value") else str(r.status),
                "final_text": r.final_text,
            }
            for r in regions
        ],
    }


@router.get("/booklets/{booklet_id}/marks-card.pdf")
def download_marks_card(
    booklet_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.student))],
):
    """Create a downloadable marks card for the student's own published result."""
    booklet = db.query(Booklet).filter(Booklet.id == booklet_id, Booklet.student_id == current_user.id).first()
    if not booklet or booklet.status != BookletStatus.locked or not booklet.exam.results_published:
        raise HTTPException(status_code=404, detail="Published result not found")
    evaluations = db.query(HumanEvaluation).filter(HumanEvaluation.booklet_id == booklet.id).all()
    marks = {evaluation.question_id: evaluation for evaluation in evaluations}
    questions = db.query(Question).filter(Question.exam_id == booklet.exam_id).order_by(Question.position).all()
    total = sum(float(evaluation.marks) for evaluation in evaluations)

    document = fitz.open()
    page = document.new_page(width=595, height=842)
    page.insert_text((48, 56), "ExamCheck · Official marks card", fontsize=18, fontname="helv", color=(0.12, 0.22, 0.26))
    page.insert_text((48, 84), booklet.exam.title, fontsize=13, fontname="helv", color=(0.12, 0.22, 0.26))
    page.insert_text((48, 108), f"Student: {current_user.full_name}   ·   Reference: {booklet.anonymised_code}", fontsize=9, fontname="helv")
    page.insert_text((48, 128), f"Subject: {booklet.exam.subject}   ·   {booklet.exam.semester}", fontsize=9, fontname="helv")
    page.draw_line((48, 151), (547, 151), color=(0.75, 0.79, 0.78), width=0.8)
    y = 179
    page.insert_text((52, y), "Question", fontsize=9, fontname="hebo")
    page.insert_text((380, y), "Awarded", fontsize=9, fontname="hebo")
    page.insert_text((468, y), "Maximum", fontsize=9, fontname="hebo")
    y += 25
    for question in questions:
        if y > 770:
            page = document.new_page(width=595, height=842)
            y = 60
        evaluation = marks.get(question.id)
        awarded = float(evaluation.marks) if evaluation else 0.0
        page.insert_text((52, y), question.number, fontsize=10, fontname="helv")
        page.insert_text((385, y), f"{awarded:g}", fontsize=10, fontname="helv")
        page.insert_text((478, y), f"{question.max_marks:g}", fontsize=10, fontname="helv")
        y += 22
    page.draw_line((48, y + 4), (547, y + 4), color=(0.75, 0.79, 0.78), width=0.8)
    y += 29
    page.insert_text((52, y), f"Total: {total:g} / {booklet.exam.total_marks:g}", fontsize=14, fontname="hebo", color=(0.12, 0.22, 0.26))
    y += 24
    page.insert_textbox((52, y, 540, y + 38), f"In words: {marks_to_words(total)} marks only", fontsize=10, fontname="helv")
    page.insert_text((48, 811), "Published result · Generated by ExamCheck", fontsize=8, fontname="helv", color=(0.4, 0.45, 0.45))
    content = document.tobytes()
    document.close()
    return Response(content=content, media_type="application/pdf", headers={
        "Content-Disposition": f'attachment; filename="ExamCheck-{booklet.anonymised_code}-marks.pdf"'
    })
