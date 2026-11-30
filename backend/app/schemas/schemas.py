"""Pydantic schemas for request/response validation."""

from __future__ import annotations
from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

class UserCreate(BaseModel):
    username: str
    email: str
    password: str
    full_name: str = ""
    role: str = "student"


class UserOut(BaseModel):
    id: str
    username: str
    email: str
    full_name: str
    role: str
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    username: str
    password: str


# ---------------------------------------------------------------------------
# Exam
# ---------------------------------------------------------------------------

class ExamCreate(BaseModel):
    title: str
    subject: str = ""
    semester: str = ""
    academic_year: str = ""
    total_marks: float = 100.0


class ExamOut(BaseModel):
    id: str
    title: str
    subject: str
    semester: str
    academic_year: str
    total_marks: float
    results_published: bool = False
    created_by: str | None = None
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class BookletAssignmentRequest(BaseModel):
    evaluator_id: str
    booklet_ids: list[str] = Field(min_length=1)


# ---------------------------------------------------------------------------
# Question
# ---------------------------------------------------------------------------

class QuestionCreate(BaseModel):
    number: str
    text: str = ""
    max_marks: float = 10.0
    is_compulsory: bool = True
    choice_group: str | None = None
    attempt_rule: str | None = None
    parent_question_id: str | None = None
    position: int = 0


class QuestionOut(BaseModel):
    id: str
    exam_id: str
    number: str
    text: str
    max_marks: float
    is_compulsory: bool
    choice_group: str | None = None
    attempt_rule: str | None = None
    parent_question_id: str | None = None
    position: int

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Rubric Criterion
# ---------------------------------------------------------------------------

class CriterionCreate(BaseModel):
    criterion_text: str
    weight: float = 1.0
    position: int = 0


class CriterionOut(BaseModel):
    id: str
    question_id: str
    criterion_text: str
    weight: float
    position: int

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Booklet
# ---------------------------------------------------------------------------

class BookletOut(BaseModel):
    id: str
    exam_id: str
    anonymised_code: str
    status: str
    processing_error: str | None = None
    assigned_to: str | None = None
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------

class PageOut(BaseModel):
    id: str
    booklet_id: str
    page_number: int
    image_path: str
    width: int
    height: int
    page_role: str

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Region
# ---------------------------------------------------------------------------

class RegionOut(BaseModel):
    id: str
    page_id: str
    question_id: str | None = None
    bbox_x: float
    bbox_y: float
    bbox_w: float
    bbox_h: float
    status: str
    transcribed_text: str
    corrected_text: str | None = None
    question_label: str | None = None
    continues_from_region_id: str | None = None
    continues_on_region_id: str | None = None
    position: int

    model_config = {"from_attributes": True}


class RegionUpdate(BaseModel):
    corrected_text: str | None = None
    question_id: str | None = None
    status: str | None = None


# ---------------------------------------------------------------------------
# Human Evaluation (grading)
# ---------------------------------------------------------------------------

class GradeSubmit(BaseModel):
    marks: float = Field(ge=0)
    comment: str = ""
    not_attempted: bool = False
    per_criterion_marks: dict | None = None


class EvaluationOut(BaseModel):
    id: str
    booklet_id: str
    question_id: str
    evaluator_id: str
    marks: float
    comment: str
    not_attempted: bool
    per_criterion_marks: dict | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Policy Rules
# ---------------------------------------------------------------------------

class PolicyRuleCreate(BaseModel):
    rules_json: dict

    @field_validator("rules_json")
    @classmethod
    def validate_rules_json(cls, rules: dict) -> dict:
        required = {"fully_met", "partially_met", "present_but_unexplained", "not_met"}

        def validate_rule(rule: dict, label: str) -> None:
            if "leniency" in rule:
                try:
                    leniency = float(rule["leniency"])
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"{label} leniency must be a number") from exc
                if not 0.25 <= leniency <= 1.5:
                    raise ValueError(f"{label} leniency must be between 0.25 and 1.5")
            level_map = rule.get("level_map")
            if level_map is None:
                return
            if not isinstance(level_map, dict):
                raise ValueError(f"{label} level_map must be an object")
            if required - level_map.keys():
                raise ValueError(f"{label} level_map must define all four evidence levels")
            for level, value in level_map.items():
                try:
                    fraction = float(value)
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"{label} {level} must be a number") from exc
                if not 0 <= fraction <= 1:
                    raise ValueError(f"{label} {level} must be between 0 and 1")

        validate_rule(rules, "Exam")
        question_rules = rules.get("questions", {})
        if not isinstance(question_rules, dict):
            raise ValueError("questions must be an object keyed by question number")
        for question_number, rule in question_rules.items():
            if not isinstance(rule, dict):
                raise ValueError(f"Policy for {question_number} must be an object")
            validate_rule(rule, f"Question {question_number}")
        partial = rules.get("partial_credit_range")
        if partial is not None:
            if not isinstance(partial, dict):
                raise ValueError("partial_credit_range must be an object")
            try:
                low, high = float(partial["min"]), float(partial["max"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("partial_credit_range must have numeric min and max") from exc
            if not 0 <= low <= high <= 1:
                raise ValueError("partial_credit_range must be ordered between 0 and 1")
        return rules


class PolicyRuleOut(BaseModel):
    id: str
    exam_id: str
    version: int
    rules_json: dict
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Research (professor-only LLM data)
# ---------------------------------------------------------------------------

class EvidenceScoreOut(BaseModel):
    id: str
    question_id: str
    booklet_id: str
    criterion_id: str
    level: str
    justification: str
    model_name: str
    prompt_version: str
    pipeline_mode: str

    model_config = {"from_attributes": True}


class PairedDataOut(BaseModel):
    question_id: str
    question_number: str
    human_marks: float | None = None
    human_comment: str = ""
    llm_evidence: list[EvidenceScoreOut] = []
    computed_marks: float | None = None


# ---------------------------------------------------------------------------
# Marks summary
# ---------------------------------------------------------------------------

class MarksSummaryRow(BaseModel):
    question_number: str
    max_marks: float
    awarded_marks: float | None = None
    status: str = "not_started"  # not_started | graded | needs_review | extra_attempt
    is_extra_attempt: bool = False
    choice_rule_note: str | None = None


class MarksSummary(BaseModel):
    rows: list[MarksSummaryRow]
    total_marks: float
    total_awarded: float
    total_in_words: str
    evaluator_name: str = ""
