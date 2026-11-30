"""Exam, question, rubric, policy rule setup router.
Available to professors (full management).
TAs and students can view exam outline if needed.
"""

from typing import Annotated, Any
from datetime import datetime, timedelta, timezone
import csv
import io
import re
import tempfile
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, File, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_role
from app.db.base import get_db, get_session_factory
from app.models.models import AuditLog, Booklet, BookletStatus, Exam, PolicyRule, Question, QuestionPaperDraft, Role, RubricCriterion, User
from app.schemas.schemas import (
    CriterionCreate,
    CriterionOut,
    ExamCreate,
    ExamOut,
    PolicyRuleCreate,
    PolicyRuleOut,
    QuestionCreate,
    QuestionOut,
)

router = APIRouter(prefix="/exams", tags=["exams"])


def _extract_pdf_text(content: bytes) -> tuple[str, str, list[str]]:
    """Read selectable PDF text and use the configured Paddle OCR on scanned pages."""
    import fitz
    document = fitz.open(stream=content, filetype="pdf")
    page_texts: list[str] = []
    scanned_pages: list[int] = []
    try:
        for index, page in enumerate(document):
            # Preserve the PDF's authored text order; geometric sorting can
            # interleave question columns and detach numbered subparts.
            text = page.get_text("text").strip()
            page_texts.append(text)
            if len(text) < 35:
                scanned_pages.append(index)
        source = "text"
        warnings: list[str] = []
        if scanned_pages:
            from app.providers.paddle_ocr import PaddleRegionDetector
            detector = PaddleRegionDetector()
            source = "text+PaddleOCR" if any(page_texts) else "PaddleOCR"
            with tempfile.TemporaryDirectory(prefix="examcheck-question-paper-") as temp_dir:
                for index in scanned_pages:
                    page = document[index]
                    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                    image_path = Path(temp_dir) / f"page-{index + 1}.png"
                    pix.save(str(image_path))
                    regions = detector.detect_regions(str(image_path), index + 1)
                    recognized = "\n".join(region.transcribed_text for region in regions if region.transcribed_text.strip())
                    if recognized:
                        page_texts[index] = recognized
                    else:
                        warnings.append(f"Page {index + 1}: no readable text was detected. Check this page against the PDF.")
    finally:
        document.close()
    text = "\n\f\n".join(f"[PAGE {i + 1}]\n{value}" for i, value in enumerate(page_texts) if value)
    return text, source, warnings


def _validate_draft_questions(raw_questions: Any) -> list[dict]:
    if not isinstance(raw_questions, list) or not raw_questions:
        raise HTTPException(status_code=422, detail="No questions could be extracted. Add them manually or upload a clearer question paper.")
    questions = []
    seen: set[str] = set()
    for index, item in enumerate(raw_questions[:100]):
        if not isinstance(item, dict):
            continue
        number = str(item.get("number", "")).strip()[:20]
        text = str(item.get("text", "")).strip()[:10000]
        try:
            max_marks = round(float(item.get("max_marks", 0)), 2)
        except (TypeError, ValueError):
            max_marks = 0
        if not number or not text or max_marks < 0 or max_marks > 1000:
            continue
        key = number.casefold()
        if key in seen:
            number = f"{number} (duplicate {index + 1})"
            key = number.casefold()
        seen.add(key)
        criteria = []
        for criterion in item.get("criteria", []) if isinstance(item.get("criteria", []), list) else []:
            if not isinstance(criterion, dict):
                continue
            criterion_text = str(criterion.get("text", "")).strip()[:2000]
            try:
                weight = round(float(criterion.get("marks", 0)), 2)
            except (TypeError, ValueError):
                continue
            if criterion_text and weight > 0:
                criteria.append({"text": criterion_text, "marks": weight, "suggested": bool(criterion.get("suggested", False))})
        try:
            pages = sorted({int(page) for page in item.get("source_pages", []) if 0 < int(page) <= 1000})
        except (TypeError, ValueError):
            pages = []
        questions.append({"number": number, "text": text, "max_marks": max_marks,
                          "criteria": criteria, "source_pages": pages,
                          "choice_group": str(item["choice_group"])[:50] if item.get("choice_group") else None,
                          "is_compulsory": bool(item.get("is_compulsory", True))})
    if not questions:
        raise HTTPException(status_code=422, detail="The extraction did not contain a complete question. Add the questions manually or try a clearer PDF.")
    return questions


def _parse_question_paper_text(document_text: str) -> tuple[list[dict], list[str]]:
    """Fast OCR/text-only parser for exam layouts with numbered parts and printed marks."""
    top_level = re.compile(r"^\s*(\d{1,2})\s*[.)]\s*(?:\(([a-z0-9ivx]+)\))?\s*$", re.I)
    subpart = re.compile(r"^\s*\(([a-z0-9ivx]+)\)\s*$", re.I)
    page_marker = re.compile(r"^\s*\[PAGE\s+(\d+)\]\s*$", re.I)
    course_marks = re.compile(r"^(.*?)\s*(\d+(?:\.\d+)?)\s*\(\s*CO\s*\d+[A-Z]?\s*\)\s*$", re.I)
    bracket_marks = re.compile(r"^(.*?)\s*[\[(]\s*(\d+(?:\.\d+)?)\s*(?:marks?|pts?)\s*[\])]\s*$", re.I)
    plain_marks = re.compile(r"^(.*?)\s+(\d+(?:\.\d+)?)\s+marks?\s*$", re.I)
    questions: list[dict] = []
    warnings: list[str] = []
    base = ""
    label = ""
    active = False
    lines: list[str] = []
    source_page = 1

    def finish(mark_value: str | None = None, trailing_text: str = "") -> None:
        nonlocal active, lines
        if not active:
            return
        if trailing_text.strip():
            lines.append(trailing_text.strip())
        prompt = " ".join(line.strip() for line in lines if line.strip())
        prompt = re.sub(r"\s+", " ", prompt).strip()
        try:
            marks = round(float(mark_value), 2) if mark_value is not None else 0.0
        except (TypeError, ValueError):
            marks = 0.0
        if prompt:
            questions.append({"number": label, "text": prompt, "max_marks": marks,
                              "criteria": [], "source_pages": [source_page],
                              "choice_group": None, "is_compulsory": True})
            if marks <= 0:
                warnings.append(f"{label}: the question was found, but its marks were not clear. Enter the correct maximum marks.")
        active = False
        lines = []

    for raw_line in document_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        page = page_marker.match(line)
        if page:
            source_page = int(page.group(1))
            continue
        heading = top_level.match(line)
        if heading:
            finish()
            base = heading.group(1)
            part = heading.group(2)
            label = f"Q{base}({part})" if part else f"Q{base}"
            active = True
            continue
        part_match = subpart.match(line)
        if part_match and base:
            finish()
            label = f"Q{base}({part_match.group(1)})"
            active = True
            continue
        if not active:
            continue
        mark_match = course_marks.match(line) or bracket_marks.match(line) or plain_marks.match(line)
        if mark_match:
            finish(mark_match.group(2), mark_match.group(1))
            continue
        lines.append(line)
    finish()

    if questions:
        no_rubric = sum(1 for question in questions if question["max_marks"] > 0)
        if no_rubric:
            warnings.append("The paper gives question marks but no marking rubric. Add professor-approved criteria to every question before approving the outline.")
        warnings.append("Check all question wording, marks, and any OR/choice instructions against the original paper.")
    return questions, list(dict.fromkeys(warnings))


def _draft_dict(draft: QuestionPaperDraft) -> dict:
    return {"id": draft.id, "exam_id": draft.exam_id, "uploaded_filename": draft.uploaded_filename,
            "page_count": draft.page_count, "extraction_source": draft.extraction_source,
            "questions": draft.questions_json, "warnings": draft.warnings_json,
            "extracted_text": draft.extracted_text,
            "status": draft.status, "processing_error": draft.processing_error,
            "applied_at": draft.applied_at.isoformat() if draft.applied_at else None,
            "created_at": draft.created_at.isoformat() if draft.created_at else None}


def run_question_paper_extraction(draft_id: str, session_factory) -> None:
    """Run selectable-text extraction or PaddleOCR and persist a reviewable draft."""
    from app.services.storage import resolve

    db = session_factory()
    try:
        draft = db.query(QuestionPaperDraft).filter(QuestionPaperDraft.id == draft_id).first()
        if not draft:
            return
        draft.status = "processing"
        db.commit()
        document_text, source, extraction_warnings = _extract_pdf_text(resolve(draft.source_path).read_bytes())
        if len(document_text.strip()) < 20:
            raise RuntimeError("No readable question text was found. Check that PaddleOCR is installed and the PDF pages are legible.")
        questions, parse_warnings = _parse_question_paper_text(document_text)
        draft.questions_json = questions
        draft.extracted_text = document_text[:50000]
        draft.warnings_json = (parse_warnings + extraction_warnings)[:30]
        draft.extraction_source = source
        draft.status = "ready"
        draft.processing_error = None
        db.add(AuditLog(user_id=draft.created_by, action="complete_question_paper_extraction",
                        entity_type="question_paper_draft", entity_id=draft.id,
                        new_value={"question_count": len(questions), "page_count": draft.page_count,
                                   "extraction_source": source}))
        db.commit()
    except Exception as exc:
        db.rollback()
        draft = db.query(QuestionPaperDraft).filter(QuestionPaperDraft.id == draft_id).first()
        if draft:
            draft.status = "failed"
            draft.processing_error = str(exc)[:1000]
            db.add(AuditLog(user_id=draft.created_by, action="fail_question_paper_extraction",
                            entity_type="question_paper_draft", entity_id=draft.id,
                            new_value={"error": draft.processing_error}))
            db.commit()
    finally:
        db.close()


@router.post("/{exam_id}/question-paper/drafts")
async def create_question_paper_draft(
    exam_id: str,
    background_tasks: BackgroundTasks,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
    file: UploadFile = File(...),
):
    """Extract a professor-review draft from a selectable or scanned question-paper PDF."""
    from app.config import get_settings
    from app.services.pdf import PdfValidationError, validate_pdf
    from app.services.storage import write_file

    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    if exam.results_published:
        raise HTTPException(status_code=409, detail="This exam is closed because results have been published")
    settings = get_settings()
    content = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    try:
        page_count = validate_pdf(content, settings.max_upload_mb * 1024 * 1024)
    except PdfValidationError as exc:
        raise HTTPException(status_code=413 if exc.code == "too_large" else 422, detail=str(exc))
    if page_count > 100:
        raise HTTPException(status_code=422, detail="Question papers are limited to 100 pages per upload.")
    draft = QuestionPaperDraft(exam_id=exam_id, uploaded_filename=(file.filename or "question-paper.pdf")[:255],
                               source_path="", page_count=page_count, extraction_source="pending",
                               questions_json=[], warnings_json=[], status="pending", created_by=current_user.id)
    db.add(draft)
    db.flush()
    draft.source_path = f"question_papers/{draft.id}/source.pdf"
    write_file(draft.source_path, content)
    db.add(AuditLog(user_id=current_user.id, action="extract_question_paper", entity_type="question_paper_draft",
                    entity_id=draft.id, new_value={"exam_id": exam_id, "page_count": page_count}))
    db.commit()
    db.refresh(draft)
    background_tasks.add_task(run_question_paper_extraction, draft.id, get_session_factory())
    return _draft_dict(draft)


@router.get("/{exam_id}/question-paper/drafts/latest")
def get_latest_question_paper_draft(
    exam_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    if not db.query(Exam.id).filter(Exam.id == exam_id).first():
        raise HTTPException(status_code=404, detail="Exam not found")
    draft = db.query(QuestionPaperDraft).filter(QuestionPaperDraft.exam_id == exam_id).order_by(QuestionPaperDraft.created_at.desc()).first()
    return _draft_dict(draft) if draft else None


@router.get("/{exam_id}/question-paper/drafts/{draft_id}/source")
def view_question_paper_source(
    exam_id: str,
    draft_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    from app.services.storage import resolve
    draft = db.query(QuestionPaperDraft).filter(QuestionPaperDraft.id == draft_id, QuestionPaperDraft.exam_id == exam_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Question-paper source not found")
    path = resolve(draft.source_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="The uploaded question-paper PDF is no longer available")
    return FileResponse(path, media_type="application/pdf", filename=draft.uploaded_filename, content_disposition_type="inline")


@router.post("/{exam_id}/question-paper/drafts/{draft_id}/apply")
def apply_question_paper_draft(
    exam_id: str,
    draft_id: str,
    payload: dict,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    draft = db.query(QuestionPaperDraft).filter(QuestionPaperDraft.id == draft_id, QuestionPaperDraft.exam_id == exam_id).first()
    if not exam or not draft:
        raise HTTPException(status_code=404, detail="Question-paper draft not found")
    if exam.results_published:
        raise HTTPException(status_code=409, detail="This exam is closed because results have been published")
    if draft.status != "ready":
        raise HTTPException(status_code=409, detail="Wait until question-paper extraction is complete before approving this outline.")
    questions = _validate_draft_questions(payload.get("questions"))
    for question in questions:
        if question["max_marks"] <= 0 or not question["criteria"]:
            raise HTTPException(status_code=422, detail=f"{question['number']} needs a positive maximum and at least one scoring criterion before approval.")
        total = sum(item["marks"] for item in question["criteria"])
        if abs(total - question["max_marks"]) > 0.02:
            raise HTTPException(status_code=422, detail=f"{question['number']} criteria add up to {total:g}, but the question is worth {question['max_marks']:g} marks. Adjust the criteria so the totals match.")
    if len({q["number"].casefold() for q in questions}) != len(questions):
        raise HTTPException(status_code=422, detail="Each question must have a unique number.")
    existing = {q.number.casefold(): q for q in db.query(Question).filter(Question.exam_id == exam_id).all()}
    has_booklets = db.query(Booklet.id).filter(Booklet.exam_id == exam_id).first() is not None
    applied, protected = [], []
    try:
        for position, item in enumerate(questions):
            q = existing.get(item["number"].casefold())
            if q and has_booklets:
                protected.append(item["number"])
                continue
            if q is None:
                q = Question(exam_id=exam_id, number=item["number"], text=item["text"], max_marks=item["max_marks"],
                             is_compulsory=item["is_compulsory"], choice_group=item["choice_group"], position=position)
                db.add(q)
                db.flush()
            else:
                q.text, q.max_marks, q.is_compulsory, q.choice_group, q.position = item["text"], item["max_marks"], item["is_compulsory"], item["choice_group"], position
                db.query(RubricCriterion).filter(RubricCriterion.question_id == q.id).delete(synchronize_session=False)
                db.flush()
            for crit_pos, criterion in enumerate(item["criteria"]):
                db.add(RubricCriterion(question_id=q.id, criterion_text=criterion["text"], weight=criterion["marks"], position=crit_pos))
            applied.append(item["number"])
        draft.questions_json = questions
        draft.applied_at = datetime.now(timezone.utc)
        db.add(AuditLog(user_id=current_user.id, action="approve_question_paper_outline", entity_type="question_paper_draft",
                        entity_id=draft.id, new_value={"applied": applied, "protected_existing": protected}))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"applied_questions": applied, "protected_existing_questions": protected,
            "message": "Approved questions and criteria are ready for answer scripts." if applied else "Existing questions were preserved because answer scripts already exist. Add any missing questions manually."}


def _can_view_exam_outline(db: Session, exam_id: str, user: User, *, allow_student_result: bool = False) -> bool:
    role = user.role.value if hasattr(user.role, "value") else str(user.role)
    if role == Role.professor.value:
        return True
    if role == Role.ta.value:
        return db.query(Booklet.id).filter(Booklet.exam_id == exam_id, Booklet.assigned_to == user.id).first() is not None
    if role == Role.student.value and allow_student_result:
        return db.query(Booklet.id).join(Exam).filter(
            Booklet.exam_id == exam_id, Booklet.student_id == user.id,
            Booklet.status == BookletStatus.locked, Exam.results_published.is_(True),
        ).first() is not None
    return False


@router.post("/{exam_id}/publish-results")
def publish_results(
    exam_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    total = db.query(Booklet.id).filter(Booklet.exam_id == exam_id).count()
    if total == 0:
        raise HTTPException(status_code=400, detail="Upload answer scripts before publishing results")
    question_count = db.query(Question.id).filter(Question.exam_id == exam_id).count()
    if question_count == 0:
        raise HTTPException(status_code=400, detail="Add the exam questions and rubric before publishing results")
    pending = db.query(Booklet.id).filter(
        Booklet.exam_id == exam_id, Booklet.status != BookletStatus.locked
    ).count()
    if pending:
        raise HTTPException(status_code=400, detail=f"Lock all booklets before publishing results ({pending} remain)")
    if exam.results_published:
        raise HTTPException(status_code=409, detail="Results are already published")
    exam.results_published = True
    exam.revaluation_deadline = datetime.now(timezone.utc) + timedelta(days=30)
    db.add(AuditLog(user_id=current_user.id, action="publish_results", entity_type="exam", entity_id=exam.id, new_value={"results_published": True}))
    db.commit()
    return {"exam_id": exam.id, "results_published": True}


@router.post("/{exam_id}/unpublish-results")
def unpublish_results(
    exam_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    """Temporarily hide a published result set and record who changed its state."""
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    if not exam.results_published:
        raise HTTPException(status_code=409, detail="Results are not currently published")
    exam.results_published = False
    exam.revaluation_deadline = None
    db.add(AuditLog(user_id=current_user.id, action="unpublish_results", entity_type="exam",
                    entity_id=exam.id, old_value={"results_published": True},
                    new_value={"results_published": False}))
    db.commit()
    return {"exam_id": exam.id, "results_published": False}


@router.get("", response_model=list[ExamOut])
def list_exams(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    role = current_user.role.value if hasattr(current_user.role, "value") else str(current_user.role)
    query = db.query(Exam)
    if role == Role.ta.value:
        query = query.join(Booklet).filter(Booklet.assigned_to == current_user.id)
    elif role == Role.student.value:
        query = query.join(Booklet).filter(Booklet.student_id == current_user.id, Booklet.status == BookletStatus.locked, Exam.results_published.is_(True))
    return query.distinct().order_by(Exam.created_at.desc()).all()


@router.post("", response_model=ExamOut)
def create_exam(
    exam_in: ExamCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    exam = Exam(
        title=exam_in.title,
        subject=exam_in.subject,
        semester=exam_in.semester,
        academic_year=exam_in.academic_year,
        total_marks=exam_in.total_marks,
        created_by=current_user.id,
    )
    db.add(exam)
    db.commit()
    db.refresh(exam)
    return exam


@router.get("/{exam_id}", response_model=ExamOut)
def get_exam(
    exam_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    if not _can_view_exam_outline(db, exam.id, current_user, allow_student_result=True):
        raise HTTPException(status_code=404, detail="Exam not found")
    return exam


# ---------------- Questions ----------------

@router.get("/{exam_id}/questions", response_model=list[QuestionOut])
def list_questions(
    exam_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    if not _can_view_exam_outline(db, exam_id, current_user):
        raise HTTPException(status_code=404, detail="Exam not found")
    return db.query(Question).filter(Question.exam_id == exam_id).order_by(Question.position).all()


@router.post("/{exam_id}/questions", response_model=QuestionOut)
def add_question(
    exam_id: str,
    q_in: QuestionCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")

    q = Question(
        exam_id=exam_id,
        number=q_in.number,
        text=q_in.text,
        max_marks=q_in.max_marks,
        is_compulsory=q_in.is_compulsory,
        choice_group=q_in.choice_group,
        attempt_rule=q_in.attempt_rule,
        parent_question_id=q_in.parent_question_id,
        position=q_in.position,
    )
    db.add(q)
    db.commit()
    db.refresh(q)
    return q


# ---------------- Rubric Criteria ----------------

@router.get("/questions/{question_id}/criteria", response_model=list[CriterionOut])
def list_criteria(
    question_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    criterion = db.query(RubricCriterion).filter(RubricCriterion.question_id == question_id).first()
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question or not _can_view_exam_outline(db, question.exam_id, current_user):
        raise HTTPException(status_code=404, detail="Rubric not found")
    return (
        db.query(RubricCriterion)
        .filter(RubricCriterion.question_id == question_id)
        .order_by(RubricCriterion.position)
        .all()
    )


@router.post("/questions/{question_id}/criteria", response_model=CriterionOut)
def add_criterion(
    question_id: str,
    c_in: CriterionCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    crit = RubricCriterion(
        question_id=question_id,
        criterion_text=c_in.criterion_text,
        weight=c_in.weight,
        position=c_in.position,
    )
    db.add(crit)
    db.commit()
    db.refresh(crit)
    return crit


# ---------------- Policy Rules ----------------

@router.get("/{exam_id}/policy-rules", response_model=list[PolicyRuleOut])
def get_policy_rules(
    exam_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    return (
        db.query(PolicyRule)
        .filter(PolicyRule.exam_id == exam_id)
        .order_by(PolicyRule.version.desc())
        .all()
    )


# ---------------- Student Blind Identity Mapping (Professor-Only) ----------------

@router.get("/{exam_id}/student-mapping")
def get_student_identity_mapping(
    exam_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    """Professor-only: Decodes anonymised barcodes to student roll numbers and names.
    TAs receive 403 Forbidden to guarantee blind evaluation integrity.
    """
    from app.models.models import Booklet
    booklets = db.query(Booklet).filter(Booklet.exam_id == exam_id).all()
    mapping = []
    for b in booklets:
        student = db.query(User).filter(User.id == b.student_id).first() if b.student_id else None
        mapping.append({
            "booklet_id": b.id,
            "anonymised_code": b.anonymised_code,
            "status": b.status.value if hasattr(b.status, "value") else str(b.status),
            "student_name": student.full_name if student else "Unassigned / External",
            "student_username": student.username if student else "N/A",
            "student_email": student.email if student else "N/A",
        })
    return mapping


@router.post("/{exam_id}/student-mapping/import")
async def import_student_identity_mapping(
    exam_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
    file: UploadFile = File(...),
):
    """Map existing anonymous booklet codes to enrolled students from CSV."""
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    if exam.results_published:
        raise HTTPException(status_code=409, detail="Student mapping is locked after results are published")
    content = await file.read(2_000_001)
    if len(content) > 2_000_000:
        raise HTTPException(status_code=413, detail="CSV file must be smaller than 2 MB")
    try:
        rows = list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))
    except UnicodeDecodeError:
        raise HTTPException(status_code=422, detail="Save the mapping as a UTF-8 CSV file")
    if not rows or not {"anonymised_code"}.issubset(rows[0].keys()) or not ({"student_email", "student_username"} & set(rows[0].keys())):
        raise HTTPException(status_code=422, detail="CSV headers must include anonymised_code and student_email or student_username")
    codes = [row.get("anonymised_code", "").strip() for row in rows]
    if any(not code for code in codes) or len(codes) != len(set(codes)):
        raise HTTPException(status_code=422, detail="Each row needs a distinct booklet code")
    resolved = []
    for row, code in zip(rows, codes):
        booklet = db.query(Booklet).filter(Booklet.exam_id == exam_id, Booklet.anonymised_code == code).first()
        if not booklet:
            raise HTTPException(status_code=422, detail=f"Booklet code {code} does not belong to this exam")
        email = row.get("student_email", "").strip().lower()
        username = row.get("student_username", "").strip()
        query = db.query(User).filter(User.role == Role.student)
        student = query.filter(User.email == email).first() if email else query.filter(User.username == username).first()
        if not student:
            raise HTTPException(status_code=422, detail=f"No enrolled student matches booklet code {code}")
        resolved.append((booklet, student))
    for booklet, student in resolved:
        previous = booklet.student_id
        booklet.student_id = student.id
        db.add(AuditLog(user_id=current_user.id, action="map_student_identity", entity_type="booklet",
                        entity_id=booklet.id, old_value={"student_id": previous}, new_value={"student_id": student.id}))
    db.commit()
    return {"mapped_count": len(resolved)}


@router.post("/{exam_id}/policy-rules", response_model=PolicyRuleOut)
def create_policy_rule(
    exam_id: str,
    p_in: PolicyRuleCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(Role.professor))],
):
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    if exam.results_published:
        raise HTTPException(status_code=409, detail="Policy rules are locked after results are published")
    known_questions = {
        question.number for question in db.query(Question).filter(Question.exam_id == exam_id).all()
    }
    unknown_questions = set(p_in.rules_json.get("questions", {})) - known_questions
    if unknown_questions:
        raise HTTPException(
            status_code=422,
            detail=f"Policy references unknown question numbers: {', '.join(sorted(unknown_questions))}",
        )
    latest = (
        db.query(PolicyRule)
        .filter(PolicyRule.exam_id == exam_id)
        .order_by(PolicyRule.version.desc())
        .first()
    )
    version = (latest.version + 1) if latest else 1

    rule = PolicyRule(
        exam_id=exam_id,
        version=version,
        rules_json=p_in.rules_json,
        created_by=current_user.id,
    )
    db.add(rule)
    db.add(AuditLog(
        user_id=current_user.id,
        action="update_exam_policy",
        entity_type="exam",
        entity_id=exam_id,
        old_value={"version": latest.version, "rules_json": latest.rules_json} if latest else None,
        new_value={"version": version, "rules_json": p_in.rules_json},
    ))
    db.commit()
    db.refresh(rule)
    return rule
