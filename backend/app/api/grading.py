"""Grading workspace endpoints: TA and Professor access.
Evaluators see only anonymised booklets, enter human marks, and submit/lock booklets.
NEVER exposes LLM evidence scores or LLM marks.
"""

import uuid
import logging
from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_role
from app.config import get_settings
from app.db.base import get_db, get_session_factory
from app.models.models import (
    AuditLog,
    Booklet,
    BookletStatus,
    ComputedMark,
    HumanEvaluation,
    LLMEvidenceScore,
    Page,
    PageRole,
    Question,
    RubricCriterion,
    Region,
    Role,
    User,
)
from app.schemas.schemas import (
    BookletOut,
    BookletAssignmentRequest,
    EvaluationOut,
    GradeSubmit,
    MarksSummary,
    MarksSummaryRow,
    PageOut,
    RegionOut,
    RegionUpdate,
)
from app.services.background import run_pipeline_for_booklet
from app.services.pdf import render_pages, validate_pdf
from app.services.storage import booklet_image_path, delete_file, write_file
from app.utils.marks_to_words import marks_to_words

router = APIRouter(prefix="/grading", tags=["grading"])
logger = logging.getLogger(__name__)
settings = get_settings()


def _require_booklet_access(booklet: Booklet, user: User, db: Session) -> None:
    """Hide unassigned scripts from evaluators; professors retain oversight access."""
    role = user.role.value if hasattr(user.role, "value") else str(user.role)
    if role == Role.ta.value and booklet.assigned_to != user.id:
        from app.models.models import RevaluationRequest, RevaluationStatus
        independent_review = db.query(RevaluationRequest.id).filter(
            RevaluationRequest.booklet_id == booklet.id,
            RevaluationRequest.assigned_to == user.id,
            RevaluationRequest.status == RevaluationStatus.under_review,
        ).first()
        if not independent_review:
            raise HTTPException(status_code=404, detail="Booklet not found")


@router.get("/exams/{exam_id}/booklets", response_model=list[BookletOut])
def list_booklets(
    exam_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.ta, Role.professor))],
):
    """List booklets for grading. Evaluator sees only anonymized codes."""
    query = db.query(Booklet).filter(Booklet.exam_id == exam_id)
    if current_user.role == Role.ta:
        query = query.filter(Booklet.assigned_to == current_user.id)
    return query.order_by(Booklet.anonymised_code).all()


@router.get("/exams/{exam_id}/evaluators")
def list_evaluators(
    exam_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    """List evaluator accounts for assignment controls."""
    from app.models.models import Exam
    if not db.query(Exam.id).filter(Exam.id == exam_id).first():
        raise HTTPException(status_code=404, detail="Exam not found")
    return [
        {"id": u.id, "name": u.full_name or u.username}
        for u in db.query(User).filter(User.role == Role.ta).order_by(User.full_name).all()
    ]


@router.post("/exams/{exam_id}/assignments")
def assign_booklets(
    exam_id: str,
    payload: BookletAssignmentRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    """Assign selected anonymised booklets to one evaluator, with an audit trail."""
    from app.models.models import Exam
    evaluator = db.query(User).filter(User.id == payload.evaluator_id, User.role == Role.ta).first()
    if not evaluator:
        raise HTTPException(status_code=404, detail="Evaluator not found")
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    if exam.results_published:
        raise HTTPException(status_code=409, detail="Assignments are locked after results are published")
    booklets = db.query(Booklet).filter(Booklet.exam_id == exam_id, Booklet.id.in_(payload.booklet_ids)).all()
    if len(booklets) != len(set(payload.booklet_ids)):
        raise HTTPException(status_code=404, detail="One or more booklets were not found for this exam")
    changed = []
    for booklet in booklets:
        if booklet.status == BookletStatus.locked:
            continue
        previous = booklet.assigned_to
        booklet.assigned_to = evaluator.id
        changed.append(booklet.id)
        db.add(AuditLog(
            user_id=current_user.id,
            action="assign_booklet",
            entity_type="booklet",
            entity_id=booklet.id,
            old_value={"assigned_to": previous},
            new_value={"assigned_to": evaluator.id},
        ))
    db.commit()
    return {"assigned_count": len(changed), "booklet_ids": changed, "evaluator": evaluator.full_name or evaluator.username}


@router.post("/exams/{exam_id}/upload-booklet", response_model=BookletOut)
async def upload_booklet(
    exam_id: str,
    background_tasks: BackgroundTasks,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
    file: UploadFile = File(...),
    student_id: str | None = None,
):
    """Professor uploads a scanned answer booklet PDF.
    Validates PDF, renders pages to images, and enqueues silent LLM pipeline.
    """
    from app.models.models import Exam
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    if exam.results_published:
        raise HTTPException(status_code=409, detail="This exam is closed because results have been published")
    question_count = db.query(Question.id).filter(Question.exam_id == exam_id).count()
    exam_questions = db.query(Question).filter(Question.exam_id == exam_id).order_by(Question.position).all()
    questions_without_rubric = [q for q in exam_questions if not q.rubric_criteria]
    questions_with_unbalanced_rubric = [q for q in exam_questions if q.rubric_criteria and
                                        abs(sum(float(c.weight) for c in q.rubric_criteria) - q.max_marks) > 0.02]
    if question_count == 0 or questions_without_rubric or questions_with_unbalanced_rubric:
        detail = "Approve the exam questions and add at least one marking criterion to every question before uploading answer scripts."
        if questions_without_rubric:
            detail += " Missing criteria for: " + ", ".join(q.number for q in questions_without_rubric[:12]) + "."
        if questions_with_unbalanced_rubric:
            detail += " Criterion marks must total the question maximum for: " + ", ".join(q.number for q in questions_with_unbalanced_rubric[:12]) + "."
        raise HTTPException(status_code=409, detail=detail)
    content = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    page_count = validate_pdf(content, max_bytes)

    # Generate anonymized barcode/code (e.g. BK-7X29)
    anon_code = f"BK-{uuid.uuid4().hex[:6].upper()}"

    booklet = Booklet(
        exam_id=exam_id,
        anonymised_code=anon_code,
        student_id=student_id,
        status=BookletStatus.uploaded,
        pdf_path=f"booklets/{anon_code}/original.pdf",
    )
    db.add(booklet)
    db.commit()
    db.refresh(booklet)

    # Preserve the original scan alongside its rendered pages for reprocessing.
    write_file(booklet.pdf_path, content)

    # Render pages to PNG
    rendered = render_pages(content, dpi=settings.page_render_dpi)
    for p in rendered:
        rel_path = booklet_image_path(booklet.id, p.number)
        write_file(rel_path, p.png)

        # Page 1 is typically cover page in Indian exams
        role = PageRole.cover if p.number == 1 else PageRole.answer
        page_obj = Page(
            booklet_id=booklet.id,
            page_number=p.number,
            image_path=rel_path,
            width=p.width,
            height=p.height,
            page_role=role,
        )
        db.add(page_obj)

    db.commit()

    # Enqueue silent background pipeline
    background_tasks.add_task(run_pipeline_for_booklet, booklet.id, get_session_factory())

    return booklet


@router.post("/booklets/{booklet_id}/retry-processing", response_model=BookletOut)
def retry_booklet_processing(
    booklet_id: str,
    background_tasks: BackgroundTasks,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    """Retry a failed scan using its already-rendered local pages."""
    booklet = db.query(Booklet).filter(Booklet.id == booklet_id).first()
    if not booklet:
        raise HTTPException(status_code=404, detail="Booklet not found")
    if booklet.status != BookletStatus.failed:
        raise HTTPException(status_code=409, detail="Only failed booklets can be retried")
    pages = db.query(Page).filter(Page.booklet_id == booklet_id).all()
    if not pages:
        raise HTTPException(status_code=409, detail="No rendered pages are available; upload the PDF again")

    booklet.status = BookletStatus.uploaded
    booklet.processing_error = None
    db.commit()
    db.refresh(booklet)
    background_tasks.add_task(run_pipeline_for_booklet, booklet.id, get_session_factory())
    return booklet


@router.delete("/booklets/{booklet_id}")
def delete_booklet(
    booklet_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    """Delete an ungraded booklet and its stored scan files."""
    booklet = db.query(Booklet).filter(Booklet.id == booklet_id).first()
    if not booklet:
        raise HTTPException(status_code=404, detail="Booklet not found")
    if booklet.exam.results_published:
        raise HTTPException(status_code=409, detail="Booklets cannot be deleted after results are published")
    if booklet.status not in {BookletStatus.uploaded, BookletStatus.failed, BookletStatus.ready}:
        raise HTTPException(status_code=409, detail="Only ungraded booklets can be deleted")
    if db.query(HumanEvaluation.id).filter(HumanEvaluation.booklet_id == booklet_id).first():
        raise HTTPException(status_code=409, detail="This booklet has human marks and cannot be deleted")

    stored_paths = [booklet.pdf_path] if booklet.pdf_path else []
    pages = db.query(Page).filter(Page.booklet_id == booklet_id).all()
    stored_paths.extend(page.image_path for page in pages if page.image_path)
    page_ids = [page.id for page in pages]
    region_ids = [row[0] for row in db.query(Region.id).filter(Region.page_id.in_(page_ids)).all()] if page_ids else []
    if region_ids:
        db.query(Region).filter(or_(
            Region.continues_from_region_id.in_(region_ids),
            Region.continues_on_region_id.in_(region_ids),
        )).update({Region.continues_from_region_id: None, Region.continues_on_region_id: None}, synchronize_session=False)
    db.query(LLMEvidenceScore).filter(LLMEvidenceScore.booklet_id == booklet_id).delete(synchronize_session=False)
    db.query(ComputedMark).filter(ComputedMark.booklet_id == booklet_id).delete(synchronize_session=False)

    deleted_code = booklet.anonymised_code
    db.add(AuditLog(
        user_id=current_user.id, action="booklet.delete", entity_type="booklet",
        entity_id=booklet_id, old_value={"anonymised_code": deleted_code, "status": booklet.status.value},
    ))
    db.delete(booklet)
    db.commit()
    for path in stored_paths:
        try:
            delete_file(path)
        except OSError:
            logger.warning("Could not remove stored file for deleted booklet %s", deleted_code)
    return {"deleted": True, "booklet_id": booklet_id, "anonymised_code": deleted_code}


@router.get("/booklets/{booklet_id}", response_model=dict)
def get_booklet_grading_data(
    booklet_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.ta, Role.professor))],
):
    """Retrieve all data required for the 2-pane Grading Workspace.
    Returns: booklet info (anonymised), pages, regions, questions outline, existing evaluations.
    CRITICAL: Does NOT return any LLM evidence scores or LLM marks.
    """
    booklet = db.query(Booklet).filter(Booklet.id == booklet_id).first()
    if not booklet:
        raise HTTPException(status_code=404, detail="Booklet not found")
    _require_booklet_access(booklet, current_user, db)

    pages = db.query(Page).filter(Page.booklet_id == booklet_id).order_by(Page.page_number).all()
    page_ids = [p.id for p in pages]

    regions = (
        db.query(Region)
        .join(Page, Region.page_id == Page.id)
        .filter(Region.page_id.in_(page_ids))
        .order_by(Page.page_number, Region.position)
        .all()
    )

    questions = db.query(Question).filter(Question.exam_id == booklet.exam_id).order_by(Question.position).all()

    # Fetch rubric criteria per question
    criteria_map = {}
    for q in questions:
        criteria_map[q.id] = [
            {"id": c.id, "text": c.criterion_text, "weight": c.weight}
            for c in q.rubric_criteria
        ]

    # Existing human evaluations
    evals = db.query(HumanEvaluation).filter(HumanEvaluation.booklet_id == booklet_id).all()
    eval_dict = {
        e.question_id: {
            "id": e.id,
            "marks": float(e.marks),
            "comment": e.comment,
            "not_attempted": e.not_attempted,
            "per_criterion_marks": e.per_criterion_marks,
        }
        for e in evals
    }

    return {
        "booklet": {
            "id": booklet.id,
            "exam_id": booklet.exam_id,
            "anonymised_code": booklet.anonymised_code,
            "status": booklet.status.value if hasattr(booklet.status, "value") else str(booklet.status),
        },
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
                "transcribed_text": r.transcribed_text,
                "corrected_text": r.corrected_text,
                "final_text": r.final_text,
                "continues_from_region_id": r.continues_from_region_id,
                "continues_on_region_id": r.continues_on_region_id,
                "position": r.position,
            }
            for r in regions
        ],
        "questions": [
            {
                "id": q.id,
                "number": q.number,
                "text": q.text,
                "max_marks": q.max_marks,
                "is_compulsory": q.is_compulsory,
                "choice_group": q.choice_group,
                "attempt_rule": q.attempt_rule,
                "criteria": criteria_map.get(q.id, []),
            }
            for q in questions
        ],
        "evaluations": eval_dict,
    }


@router.get("/pages/{page_id}/image")
def get_page_image(
    page_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.ta, Role.professor, Role.student))],
):
    """Stream rendered page image."""
    from fastapi.responses import FileResponse
    from app.services.storage import resolve

    page = db.query(Page).filter(Page.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    booklet = db.query(Booklet).filter(Booklet.id == page.booklet_id).first()
    if not booklet:
        raise HTTPException(status_code=404, detail="Page not found")
    role = current_user.role.value if hasattr(current_user.role, "value") else str(current_user.role)
    if role == Role.student.value:
        if booklet.student_id != current_user.id or booklet.status != BookletStatus.locked or not booklet.exam.results_published:
            raise HTTPException(status_code=404, detail="Page not found")
    else:
        _require_booklet_access(booklet, current_user, db)

    file_path = resolve(page.image_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Page image file missing")

    return FileResponse(file_path, media_type="image/png")


@router.patch("/regions/{region_id}", response_model=RegionOut)
def update_region(
    region_id: str,
    body: RegionUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.ta, Role.professor))],
):
    """Evaluator can correct transcribed text or reassign question/status.
    Preserves original transcribed text; saves to corrected_text.
    """
    region = db.query(Region).filter(Region.id == region_id).first()
    if not region:
        raise HTTPException(status_code=404, detail="Region not found")
    page = db.query(Page).filter(Page.id == region.page_id).first()
    booklet = db.query(Booklet).filter(Booklet.id == page.booklet_id).first() if page else None
    if not booklet:
        raise HTTPException(status_code=404, detail="Region not found")
    _require_booklet_access(booklet, current_user, db)
    if booklet.status == BookletStatus.locked:
        raise HTTPException(status_code=400, detail="Cannot change a locked booklet")

    if body.corrected_text is not None:
        region.corrected_text = body.corrected_text
    if body.question_id is not None:
        region.question_id = body.question_id
    if body.status is not None:
        region.status = body.status

    db.commit()
    db.refresh(region)
    return region


@router.post("/booklets/{booklet_id}/questions/{question_id}/grade", response_model=EvaluationOut)
def submit_question_grade(
    booklet_id: str,
    question_id: str,
    grade: GradeSubmit,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.ta, Role.professor))],
):
    """Enter human marks for a question.
    Validations:
      - Marks <= max_marks
      - 0.5 step increments (half marks)
      - If not_attempted, marks forced to 0
    """
    booklet = db.query(Booklet).filter(Booklet.id == booklet_id).first()
    if not booklet:
        raise HTTPException(status_code=404, detail="Booklet not found")
    _require_booklet_access(booklet, current_user, db)
    if booklet.status == BookletStatus.locked:
        raise HTTPException(status_code=400, detail="Cannot grade a locked booklet")

    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    if question.exam_id != booklet.exam_id:
        raise HTTPException(status_code=404, detail="Question not found")

    if grade.not_attempted:
        marks_value = 0.0
    else:
        # Validate max marks
        if grade.marks > question.max_marks:
            raise HTTPException(
                status_code=400,
                detail=f"Marks ({grade.marks}) exceed question max marks ({question.max_marks})",
            )
        # Validate 0.5 step increments
        if (grade.marks * 2) % 1 != 0:
            raise HTTPException(
                status_code=400,
                detail="Marks must be in half-mark (0.5) increments",
            )
        marks_value = float(grade.marks)

    eval_record = (
        db.query(HumanEvaluation)
        .filter(
            HumanEvaluation.booklet_id == booklet_id,
            HumanEvaluation.question_id == question_id,
        )
        .first()
    )

    old_val = {"marks": float(eval_record.marks)} if eval_record else None

    if eval_record:
        eval_record.marks = marks_value
        eval_record.comment = grade.comment
        eval_record.not_attempted = grade.not_attempted
        eval_record.per_criterion_marks = grade.per_criterion_marks
        eval_record.evaluator_id = current_user.id
    else:
        eval_record = HumanEvaluation(
            booklet_id=booklet_id,
            question_id=question_id,
            evaluator_id=current_user.id,
            marks=marks_value,
            comment=grade.comment,
            not_attempted=grade.not_attempted,
            per_criterion_marks=grade.per_criterion_marks,
        )
        db.add(eval_record)

    # Set booklet to grading in progress
    if booklet.status in [BookletStatus.ready, BookletStatus.uploaded]:
        booklet.status = BookletStatus.grading

    # Audit log
    audit = AuditLog(
        user_id=current_user.id,
        action="grade_question",
        entity_type="human_evaluation",
        entity_id=f"{booklet_id}_{question_id}",
        old_value=old_val,
        new_value={"marks": marks_value, "not_attempted": grade.not_attempted},
    )
    db.add(audit)

    db.commit()
    db.refresh(eval_record)
    return eval_record


@router.delete("/booklets/{booklet_id}/questions/{question_id}/grade")
def delete_question_grade(
    booklet_id: str,
    question_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.ta, Role.professor))],
):
    """Undo a saved mark while keeping a complete audit trail."""
    booklet = db.query(Booklet).filter(Booklet.id == booklet_id).first()
    if not booklet:
        raise HTTPException(status_code=404, detail="Booklet not found")
    _require_booklet_access(booklet, current_user, db)
    if booklet.status == BookletStatus.locked:
        raise HTTPException(status_code=400, detail="Cannot change a locked booklet")
    question = db.query(Question).filter(Question.id == question_id, Question.exam_id == booklet.exam_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    evaluation = db.query(HumanEvaluation).filter(
        HumanEvaluation.booklet_id == booklet_id, HumanEvaluation.question_id == question_id
    ).first()
    if not evaluation:
        raise HTTPException(status_code=404, detail="Saved grade not found")
    old_value = {"marks": float(evaluation.marks), "comment": evaluation.comment,
                 "not_attempted": evaluation.not_attempted}
    db.delete(evaluation)
    db.add(AuditLog(user_id=current_user.id, action="undo_grade", entity_type="human_evaluation",
                    entity_id=f"{booklet_id}_{question_id}", old_value=old_value,
                    new_value={"removed": True}))
    db.commit()
    return {"status": "undone"}


@router.get("/booklets/{booklet_id}/marks-summary", response_model=MarksSummary)
def get_marks_summary(
    booklet_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.ta, Role.professor))],
):
    """Indian answer-booklet front-page marks grid.
    Computes question-wise marks, total in figures AND in words (e.g. 'Forty-two and a half').
    """
    booklet = db.query(Booklet).filter(Booklet.id == booklet_id).first()
    if not booklet:
        raise HTTPException(status_code=404, detail="Booklet not found")
    _require_booklet_access(booklet, current_user, db)

    questions = db.query(Question).filter(Question.exam_id == booklet.exam_id).order_by(Question.position).all()
    evals = {
        e.question_id: e
        for e in db.query(HumanEvaluation).filter(HumanEvaluation.booklet_id == booklet_id).all()
    }

    # Group questions by choice_group or attempt_rule to identify extra attempts
    choice_groups: dict[str, list[Question]] = {}
    attempt_groups: dict[str, list[Question]] = {}
    for q in questions:
        if q.choice_group:
            choice_groups.setdefault(q.choice_group, []).append(q)
        if q.attempt_rule:
            attempt_groups.setdefault(q.attempt_rule, []).append(q)

    # Determine which questions are extra attempts
    extra_attempt_qids = set()

    # 1. Handle choice groups e.g. Q3 OR Q4 (allowed: 1)
    for cgroup, qlist in choice_groups.items():
        attempted = [q for q in qlist if q.id in evals and not evals[q.id].not_attempted]
        if len(attempted) > 1:
            # Sort descending by marks awarded; keep highest 1, flag the rest as extra
            attempted.sort(key=lambda x: float(evals[x.id].marks), reverse=True)
            for extra_q in attempted[1:]:
                extra_attempt_qids.add(extra_q.id)

    # 2. Handle attempt rules e.g. best_2_of_3 for sub-questions
    for rule, qlist in attempt_groups.items():
        if rule == "best_2_of_3":
            attempted = [q for q in qlist if q.id in evals and not evals[q.id].not_attempted]
            if len(attempted) > 2:
                attempted.sort(key=lambda x: float(evals[x.id].marks), reverse=True)
                for extra_q in attempted[2:]:
                    extra_attempt_qids.add(extra_q.id)

    rows: list[MarksSummaryRow] = []
    total_max = 0.0
    total_awarded = 0.0

    for q in questions:
        ev = evals.get(q.id)
        is_extra = q.id in extra_attempt_qids

        if not q.choice_group or not is_extra:
            total_max += q.max_marks

        if ev:
            awarded = float(ev.marks)
            if not is_extra:
                total_awarded += awarded
            status_val = "extra_attempt" if is_extra else "graded"
        else:
            awarded = None
            status_val = "not_started"

        note = None
        if is_extra:
            note = f"Extra attempt (Best-N choice rule applied — excluded from total)"
        elif q.choice_group:
            note = f"Internal Choice: {q.choice_group}"
        elif q.attempt_rule:
            note = f"Rule: {q.attempt_rule}"

        rows.append(
            MarksSummaryRow(
                question_number=q.number,
                max_marks=q.max_marks,
                awarded_marks=awarded,
                status=status_val,
                is_extra_attempt=is_extra,
                choice_rule_note=note,
            )
        )

    return MarksSummary(
        rows=rows,
        total_marks=total_max,
        total_awarded=total_awarded,
        total_in_words=marks_to_words(total_awarded),
        evaluator_name=current_user.full_name or current_user.username,
    )


@router.post("/booklets/{booklet_id}/lock")
def submit_and_lock_booklet(
    booklet_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.ta, Role.professor))],
):
    """Submit and lock booklet after grading is complete."""
    booklet = db.query(Booklet).filter(Booklet.id == booklet_id).first()
    if not booklet:
        raise HTTPException(status_code=404, detail="Booklet not found")

    _require_booklet_access(booklet, current_user, db)
    if booklet.status == BookletStatus.locked:
        raise HTTPException(status_code=400, detail="Booklet is already locked")
    question_ids = {q.id for q in db.query(Question.id).filter(Question.exam_id == booklet.exam_id).all()}
    graded_ids = {e.question_id for e in db.query(HumanEvaluation.question_id).filter(HumanEvaluation.booklet_id == booklet_id).all()}
    if question_ids - graded_ids:
        raise HTTPException(status_code=400, detail="Grade every question before submitting the booklet")

    booklet.status = BookletStatus.locked
    db.commit()
    return {"message": "Booklet locked successfully", "status": "locked"}
