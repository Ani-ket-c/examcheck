"""Research router: PROFESSOR ONLY.
Returns hidden LLM evidence scores, computed marks, and paired research data.
CRITICAL: Returns 403 Forbidden to any TA or Student request!
"""

import csv
import io
import json
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.db.base import get_db
from app.models.models import (
    Booklet,
    ComputedMark,
    Exam,
    HumanEvaluation,
    LLMEvidenceScore,
    Question,
    Role,
    RubricCriterion,
    User,
    BookletStatus,
)
from app.schemas.schemas import EvidenceScoreOut, PairedDataOut

router = APIRouter(prefix="/research", tags=["research"])


@router.get("/summary/{exam_id}", dependencies=[Depends(require_role(Role.professor))])
def get_collection_summary(exam_id: str, db: Annotated[Session, Depends(get_db)]):
    """Return collection health only; do not expose a comparison view to evaluators."""
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    booklets = db.query(Booklet).filter(Booklet.exam_id == exam_id).all()
    booklet_ids = [b.id for b in booklets]
    evidence_count = db.query(LLMEvidenceScore).filter(
        LLMEvidenceScore.booklet_id.in_(booklet_ids)
    ).count() if booklet_ids else 0
    computed_count = db.query(ComputedMark).filter(
        ComputedMark.booklet_id.in_(booklet_ids)
    ).count() if booklet_ids else 0
    human_count = db.query(HumanEvaluation).filter(
        HumanEvaluation.booklet_id.in_(booklet_ids)
    ).count() if booklet_ids else 0
    statuses = {}
    for booklet in booklets:
        key = booklet.status.value if hasattr(booklet.status, "value") else str(booklet.status)
        statuses[key] = statuses.get(key, 0) + 1
    return {
        "exam_id": exam.id,
        "booklets": len(booklets),
        "evidence_records": evidence_count,
        "computed_records": computed_count,
        "human_records": human_count,
        "status_counts": statuses,
        "collection_ready": len(booklets) > 0 and evidence_count > 0,
    }


@router.get(
    "/evidence-scores/{booklet_id}",
    response_model=list[EvidenceScoreOut],
    dependencies=[Depends(require_role(Role.professor))],
)
def get_booklet_evidence_scores(
    booklet_id: str,
    db: Annotated[Session, Depends(get_db)],
):
    """Professor-only: get raw LLM evidence scores for a booklet."""
    return (
        db.query(LLMEvidenceScore)
        .filter(LLMEvidenceScore.booklet_id == booklet_id)
        .all()
    )


@router.get(
    "/computed-marks/{booklet_id}",
    response_model=list[dict],
    dependencies=[Depends(require_role(Role.professor))],
)
def get_booklet_computed_marks(
    booklet_id: str,
    db: Annotated[Session, Depends(get_db)],
):
    """Professor-only: get deterministic policy-computed marks for a booklet."""
    marks = (
        db.query(ComputedMark)
        .filter(ComputedMark.booklet_id == booklet_id)
        .all()
    )
    return [
        {
            "id": m.id,
            "booklet_id": m.booklet_id,
            "question_id": m.question_id,
            "evidence_based_marks": float(m.evidence_based_marks),
            "policy_version": m.policy_version,
            "pipeline_mode": m.pipeline_mode.value if hasattr(m.pipeline_mode, "value") else str(m.pipeline_mode),
        }
        for m in marks
    ]


@router.get(
    "/paired-data/{exam_id}",
    response_model=list[dict],
    dependencies=[Depends(require_role(Role.professor))],
)
def get_paired_data(
    exam_id: str,
    db: Annotated[Session, Depends(get_db)],
):
    """Professor-only: get paired Human marks vs LLM Evidence & Computed Marks for an exam.
    Returns side-by-side data for analysis/research.
    """
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")

    booklets = db.query(Booklet).filter(Booklet.exam_id == exam_id).all()
    questions = db.query(Question).filter(Question.exam_id == exam_id).order_by(Question.position).all()

    result = []
    for b in booklets:
        human_evals = {
            e.question_id: e
            for e in db.query(HumanEvaluation).filter(HumanEvaluation.booklet_id == b.id).all()
        }
        computed_marks = {
            m.question_id: m
            for m in db.query(ComputedMark).filter(ComputedMark.booklet_id == b.id).all()
        }
        evidence_scores = (
            db.query(LLMEvidenceScore)
            .filter(LLMEvidenceScore.booklet_id == b.id)
            .all()
        )

        b_entry = {
            "booklet_id": b.id,
            "anonymised_code": b.anonymised_code,
            "status": b.status.value if hasattr(b.status, "value") else str(b.status),
            "questions": [],
        }

        for q in questions:
            hev = human_evals.get(q.id)
            cm = computed_marks.get(q.id)
            q_ev = [
                {
                    "criterion_id": ev.criterion_id,
                    "level": ev.level.value if hasattr(ev.level, "value") else str(ev.level),
                    "justification": ev.justification,
                    "model_name": ev.model_name,
                    "prompt_version": ev.prompt_version,
                }
                for ev in evidence_scores
                if ev.question_id == q.id
            ]

            b_entry["questions"].append({
                "question_id": q.id,
                "question_number": q.number,
                "max_marks": q.max_marks,
                "human_marks": float(hev.marks) if hev else None,
                "human_comment": hev.comment if hev else "",
                "human_not_attempted": hev.not_attempted if hev else False,
                "llm_computed_marks": float(cm.evidence_based_marks) if cm else None,
                "llm_evidence_scores": q_ev,
            })

        result.append(b_entry)

    return result


@router.get(
    "/export/{exam_id}",
    dependencies=[Depends(require_role(Role.professor))],
)
def export_paired_dataset(
    exam_id: str,
    db: Annotated[Session, Depends(get_db)],
    format: str = Query("json", pattern="^(json|csv)$"),
):
    """Export paired dataset as JSON or CSV for future model training."""
    paired = get_paired_data(exam_id, db)

    if format == "json":
        return Response(
            content=json.dumps(paired, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=exam_{exam_id}_paired.json"},
        )

    # Flatten to CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "booklet_code",
        "question_number",
        "max_marks",
        "human_marks",
        "human_comment",
        "human_not_attempted",
        "llm_computed_marks",
        "llm_evidence_summary",
    ])

    for b in paired:
        for q in b["questions"]:
            ev_summary = "; ".join(
                f"{ev['level']}: {ev['justification']}" for ev in q["llm_evidence_scores"]
            )
            writer.writerow([
                b["anonymised_code"],
                q["question_number"],
                q["max_marks"],
                q["human_marks"] if q["human_marks"] is not None else "",
                q["human_comment"],
                q["human_not_attempted"],
                q["llm_computed_marks"] if q["llm_computed_marks"] is not None else "",
                ev_summary,
            ])

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=exam_{exam_id}_paired.csv"},
    )
