"""Background task runner for silent data collection.

Runs the LLM pipeline in the background after booklet upload.
Never blocks the evaluator UI. Failures logged and retried.
"""

from __future__ import annotations
import logging
import re
import traceback
from sqlalchemy.orm import Session
from app.models.models import (
    Booklet, Page, Region, Question, RubricCriterion,
    LLMEvidenceScore, ComputedMark, PolicyRule, BookletStatus, PipelineMode,
    RegionStatus,
)
from app.pipeline.orchestrator import PipelineOrchestrator
from app.services.storage import resolve
from app.config import get_settings

logger = logging.getLogger(__name__)
MAX_RETRIES = 3


def run_pipeline_for_booklet(booklet_id: str, db_factory):
    """Prepare OCR for grading, then collect hidden evidence in the background."""
    settings = get_settings()
    ocr_complete = False
    
    for attempt in range(1, MAX_RETRIES + 1):
        db: Session = db_factory()
        try:
            booklet = db.query(Booklet).filter(Booklet.id == booklet_id).first()
            if not booklet:
                logger.error(f"Booklet {booklet_id} not found")
                return

            booklet.status = BookletStatus.processing
            booklet.processing_error = None
            db.commit()

            # Get pages
            pages = db.query(Page).filter(Page.booklet_id == booklet_id).order_by(Page.page_number).all()
            page_infos = [
                {"page_id": p.id, "image_path": str(resolve(p.image_path)), "page_number": p.page_number}
                for p in pages
            ]

            # Run pipeline
            orchestrator = PipelineOrchestrator()

            # Stage 1: Scan
            scan_result = orchestrator.run_scan(booklet_id, page_infos)

            # Update page roles
            for page_id, role in scan_result.page_roles.items():
                db.query(Page).filter(Page.id == page_id).update({"page_role": role})

            # Get questions and criteria for this exam
            questions = db.query(Question).filter(Question.exam_id == booklet.exam_id).all()
            q_list = [{"id": q.id, "text": q.text, "max_marks": q.max_marks, "number": q.number} for q in questions]

            # Match explicit question headings, then keep associating following
            # OCR lines with that question until the next heading. This is
            # needed because OCR usually detects each handwritten line as a
            # separate region and only the heading carries a question number.
            q_by_label = {}
            for q in questions:
                normalized = re.sub(r"[^A-Z0-9()]", "", q.number.upper())
                q_by_label[normalized] = q.id

            def normalize_label(label: str | None) -> str:
                normalized = re.sub(r"[^A-Z0-9()]", "", (label or "").upper())
                if normalized.startswith("QUESTION"):
                    normalized = "Q" + normalized[len("QUESTION"):]
                return normalized

            active_question_id = None
            latest_region_by_question: dict[str, Region] = {}
            page_number_by_id = {page.id: page.page_number for page in pages}

            # PaddleOCR returns one detection per text line. Collapse those
            # lines into answer blocks per page, question, and admissibility
            # status so the reviewer sees a coherent response instead of a
            # separate card for every line.
            grouped_regions: dict[tuple[str, str | None, str], dict] = {}
            for region_data in scan_result.regions:
                label = region_data.get("question_label", "")
                text = str(region_data.get("transcribed_text", "")).strip()
                if re.match(r"^(?:test\s+focus|synthetic\s+test\s+script|exam\s+copy|rough\s+work)\b", text, re.I):
                    active_question_id = None

                normalized_label = normalize_label(label)
                if normalized_label:
                    active_question_id = q_by_label.get(normalized_label)
                    question_id = active_question_id
                else:
                    question_id = active_question_id

                key = (region_data["page_id"], question_id, region_data["status"])
                x0 = float(region_data["bbox_x"])
                y0 = float(region_data["bbox_y"])
                x1 = x0 + float(region_data["bbox_w"])
                y1 = y0 + float(region_data["bbox_h"])
                block = grouped_regions.get(key)
                if block is None:
                    grouped_regions[key] = {
                        "page_id": region_data["page_id"], "question_id": question_id,
                        "status": region_data["status"], "x0": x0, "y0": y0,
                        "x1": x1, "y1": y1, "texts": [text] if text else [],
                        "label": label, "position": region_data.get("position", 0),
                        "continues_from_previous_page": bool(region_data.get("continues_from_previous_page", False)),
                    }
                else:
                    block["x0"] = min(block["x0"], x0)
                    block["y0"] = min(block["y0"], y0)
                    block["x1"] = max(block["x1"], x1)
                    block["y1"] = max(block["y1"], y1)
                    if text:
                        block["texts"].append(text)
                    if not block["label"] and label:
                        block["label"] = label
                    block["continues_from_previous_page"] |= bool(region_data.get("continues_from_previous_page", False))

            # Create one stored region for each grouped answer block.
            for block in grouped_regions.values():
                question_id = block["question_id"]
                region = Region(
                    page_id=block["page_id"],
                    question_id=question_id,
                    bbox_x=block["x0"],
                    bbox_y=block["y0"],
                    bbox_w=max(0.0, block["x1"] - block["x0"]),
                    bbox_h=max(0.0, block["y1"] - block["y0"]),
                    status=block["status"],
                    transcribed_text="\n".join(block["texts"]),
                    question_label=block["label"],
                    position=block["position"],
                )
                db.add(region)
                db.flush()
                previous_region = latest_region_by_question.get(question_id) if question_id else None
                if previous_region and previous_region.page_id != region.page_id:
                    previous_page_number = page_number_by_id.get(previous_region.page_id, 0)
                    current_page_number = page_number_by_id.get(region.page_id, 0)
                    is_continuation = (
                        current_page_number == previous_page_number + 1
                        and (not normalize_label(block["label"]) or block["continues_from_previous_page"])
                    )
                    if is_continuation:
                        region.continues_from_region_id = previous_region.id
                        previous_region.continues_on_region_id = region.id
                if question_id:
                    latest_region_by_question[question_id] = region
            db.flush()

            # Human grading should not wait for local LLM evidence scoring.
            # Persist the OCR regions and make the copy available immediately;
            # the evidence and policy stages continue silently below.
            booklet.status = BookletStatus.ready
            booklet.processing_error = None
            db.commit()
            ocr_complete = True

            # Stage 2: Evidence scoring
            all_regions = db.query(Region).join(Page).filter(Page.booklet_id == booklet_id).all()
            region_dicts = [
                {"id": r.id, "question_id": r.question_id, "transcribed_text": r.transcribed_text}
                for r in all_regions if r.question_id and r.status == RegionStatus.active
            ]
            criteria = db.query(RubricCriterion).join(Question).filter(
                Question.exam_id == booklet.exam_id
            ).all()
            crit_dicts = [
                {"id": c.id, "question_id": c.question_id, "criterion_text": c.criterion_text, "weight": c.weight}
                for c in criteria
            ]

            evidence_result = orchestrator.run_evidence(booklet_id, region_dicts, crit_dicts, q_list)

            # Store evidence scores
            pipeline_mode = PipelineMode.simple if settings.pipeline_mode == "simple" else PipelineMode.agentic
            for score_data in evidence_result.scores:
                evidence = LLMEvidenceScore(
                    booklet_id=score_data["booklet_id"],
                    question_id=score_data["question_id"],
                    criterion_id=score_data["criterion_id"],
                    level=score_data["level"],
                    justification=score_data["justification"],
                    model_name=(
                        "mock" if settings.llm_provider == "mock"
                        else settings.llm_model if settings.llm_provider == "ollama"
                        else settings.groq_model
                    ),
                    prompt_version=f"{settings.llm_provider}-v2",
                    pipeline_mode=pipeline_mode,
                )
                db.add(evidence)

            # Stage 3: Policy
            policy = db.query(PolicyRule).filter(
                PolicyRule.exam_id == booklet.exam_id
            ).order_by(PolicyRule.version.desc()).first()
            policy_dict = policy.rules_json if policy else {}

            marks_result = orchestrator.run_policy(evidence_result.scores, policy_dict, q_list)

            for mark_data in marks_result.marks:
                cm = ComputedMark(
                    booklet_id=mark_data["booklet_id"],
                    question_id=mark_data["question_id"],
                    evidence_based_marks=mark_data["evidence_based_marks"],
                    policy_version=policy.version if policy else 1,
                    pipeline_mode=pipeline_mode,
                )
                db.add(cm)

            booklet.status = BookletStatus.ready
            db.commit()
            logger.info(f"Pipeline completed for booklet {booklet_id}")
            return

        except Exception as e:
            db.rollback()
            if ocr_complete:
                logger.error(f"OCR is ready for booklet {booklet_id}; hidden evidence collection failed: {e}")
                return
            logger.error(f"Pipeline attempt {attempt}/{MAX_RETRIES} failed for booklet {booklet_id}: {e}")
            logger.debug(traceback.format_exc())
            if attempt == MAX_RETRIES:
                try:
                    booklet = db.query(Booklet).filter(Booklet.id == booklet_id).first()
                    if booklet:
                        booklet.status = BookletStatus.failed
                        booklet.processing_error = "Scan processing failed. Please retry or request support."
                        db.commit()
                except Exception:
                    pass
                logger.error(f"All {MAX_RETRIES} pipeline attempts failed for booklet {booklet_id}")
        finally:
            db.close()
