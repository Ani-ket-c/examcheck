"""Simple pipeline implementations — one function per stage, one LLM call per stage.

PIPELINE_MODE=simple (the default). Built first, used as fallback for agentic mode.
"""

from __future__ import annotations
import logging
import re
from app.pipeline.interfaces import ScanResult, EvidenceScoreResult, ComputedMarkResult
from app.providers.llm_provider import LLMProvider, RegionDetector, EvidenceResult

logger = logging.getLogger(__name__)


class SimpleScanStage:
    """Stage 1: Scan and admissibility. Uses RegionDetector to find regions."""

    def __init__(self, detector: RegionDetector, llm: LLMProvider):
        self.detector = detector
        self.llm = llm

    def run(self, booklet_id: str, page_image_paths: list[dict]) -> ScanResult:
        page_roles = {}
        all_regions = []

        previous_page_text = ""
        for page_info in page_image_paths:
            page_id = page_info["page_id"]
            image_path = page_info["image_path"]
            page_number = page_info["page_number"]

            detections = self.detector.detect_regions(image_path, page_number)
            detections.sort(key=lambda d: (d.bbox_y, d.bbox_x))
            # Make the human grading workspace available as soon as OCR finishes.
            # Per-page vision calls here used to block this scan stage for minutes
            # per page on local models. Use clear OCR cues for page routing; the
            # separate evidence stage continues in the background after readiness.
            page_text = "\n".join(d.transcribed_text for d in detections)
            has_question_heading = any(d.question_label for d in detections) or bool(
                re.search(r"\bQ(?:uestion)?\s*\d+\s*(?:\(\s*[a-z0-9ivx]+\s*\))?", page_text, re.I)
            )
            if not detections:
                role = "cover" if page_number == 1 else "blank"
            elif page_number == 1 and not has_question_heading:
                role = "cover"
            elif re.search(r"\brough\s*(?:work|page|sheet)\b|\bfor rough work only\b", page_text, re.I):
                role = "rough_work"
            else:
                role = "answer"
            page_roles[page_id] = role
            if role != "answer":
                previous_page_text = ""
                continue

            for i, det in enumerate(detections):
                all_regions.append({
                    "page_id": page_id,
                    "bbox_x": det.bbox_x,
                    "bbox_y": det.bbox_y,
                    "bbox_w": det.bbox_w,
                    "bbox_h": det.bbox_h,
                    "question_label": det.question_label,
                    "status": det.status,
                    "transcribed_text": det.transcribed_text,
                    "continues_from_previous_page": det.continues_from_previous_page,
                    "position": i,
                })
            previous_page_text = "\n".join(d.transcribed_text for d in detections)[-3000:]

        return ScanResult(page_roles=page_roles, regions=all_regions)


class SimpleEvidenceStage:
    """Stage 2: Evidence scoring (LLM, hidden). One LLM call per question."""

    def __init__(self, llm: LLMProvider):
        self.llm = llm

    def run(
        self,
        booklet_id: str,
        regions: list[dict],
        criteria: list[dict],
        questions: list[dict],
    ) -> EvidenceScoreResult:
        all_scores = []

        # Group regions by question
        q_regions: dict[str, list[dict]] = {}
        for r in regions:
            qid = r.get("question_id")
            if qid:
                q_regions.setdefault(qid, []).append(r)

        for q in questions:
            qid = q["id"]
            q_criteria = [c for c in criteria if c["question_id"] == qid]
            if not q_criteria:
                continue

            # Concatenate all region texts for this question
            q_regs = q_regions.get(qid, [])
            full_text = "\n".join(r.get("transcribed_text", "") for r in q_regs)
            if not full_text.strip():
                # Avoid spending a long local-model request on an empty OCR
                # response. The human can still inspect and grade the scan.
                logger.info("Skipping hidden evidence request for question %s: OCR found no answer text", q.get("number", qid))
                continue

            try:
                results = self.llm.generate_evidence_scores(
                    transcribed_text=full_text,
                    question_text=q.get("text", ""),
                    criteria=[{"id": c["id"], "criterion_text": c["criterion_text"], "weight": c.get("weight", 1.0)} for c in q_criteria],
                )
                for ev in results:
                    criterion = next((c for c in q_criteria if c["id"] == ev.criterion_id), {})
                    all_scores.append({
                        "booklet_id": booklet_id,
                        "question_id": qid,
                        "criterion_id": ev.criterion_id,
                        "level": ev.level,
                        "justification": ev.justification,
                        "weight": criterion.get("weight", 1.0),
                    })
            except Exception as e:
                logger.error(f"Evidence scoring failed for question {qid}: {e}")

        return EvidenceScoreResult(scores=all_scores)


class SimplePolicyStage:
    """Stage 3: Policy rules. DETERMINISTIC CODE, NOT AN LLM.
    
    Converts evidence levels to marks using configurable policy rules.
    """

    # Default level-to-fraction mapping
    DEFAULT_LEVEL_MAP = {
        "fully_met": 1.0,
        "partially_met": 0.55,
        "present_but_unexplained": 0.2,
        "not_met": 0.0,
    }

    def run(
        self,
        evidence_scores: list[dict],
        policy_rules: dict,
        questions: list[dict],
    ) -> ComputedMarkResult:
        default_level_map = policy_rules.get("level_map", self.DEFAULT_LEVEL_MAP)
        default_leniency = policy_rules.get("leniency", 1.0)
        question_rules = policy_rules.get("questions", {})
        marks = []

        # Group scores by question
        q_scores: dict[str, list[dict]] = {}
        for s in evidence_scores:
            q_scores.setdefault(s["question_id"], []).append(s)

        q_lookup = {q["id"]: q for q in questions}

        for qid, scores in q_scores.items():
            q = q_lookup.get(qid)
            if not q:
                continue
            q_rules = question_rules.get(q.get("number", ""), {})
            level_map = q_rules.get("level_map", default_level_map)
            leniency = q_rules.get("leniency", default_leniency)
            max_marks = q.get("max_marks", 10.0)

            # Weighted average of criterion scores
            total_weight = 0.0
            weighted_sum = 0.0
            for s in scores:
                level = s["level"]
                fraction = level_map.get(level, 0.0)
                weight = max(0.0, float(s.get("weight", 1.0)))
                weighted_sum += fraction * weight
                total_weight += weight

            if total_weight > 0:
                raw = (weighted_sum / total_weight) * max_marks * leniency
            else:
                raw = 0.0

            # Round to 0.5 steps (Indian convention)
            rounded = round(raw * 2) / 2
            rounded = max(0.0, min(max_marks, rounded))

            marks.append({
                "booklet_id": scores[0]["booklet_id"],
                "question_id": qid,
                "evidence_based_marks": rounded,
            })

        return ComputedMarkResult(marks=marks)
