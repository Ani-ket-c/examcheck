"""ORM models for ExamCheck.

All tables listed in the spec: users, exams, questions, rubric_criteria,
booklets, pages, regions, human_evaluations, llm_evidence_scores,
policy_rules, computed_marks, audit_log.
"""

from datetime import datetime, timezone
import enum
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base, TimestampMixin, UUIDMixin


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class Role(str, enum.Enum):
    student = "student"
    ta = "ta"
    professor = "professor"


class PageRole(str, enum.Enum):
    answer = "answer"
    rough_work = "rough_work"
    blank = "blank"
    cover = "cover"


class RegionStatus(str, enum.Enum):
    active = "active"
    crossed_out = "crossed_out"
    uninterpretable = "uninterpretable"


class BookletStatus(str, enum.Enum):
    uploaded = "uploaded"
    processing = "processing"
    failed = "failed"
    ready = "ready"
    grading = "grading"
    submitted = "submitted"
    locked = "locked"


class EvidenceLevel(str, enum.Enum):
    fully_met = "fully_met"
    partially_met = "partially_met"
    present_but_unexplained = "present_but_unexplained"
    not_met = "not_met"


class PipelineMode(str, enum.Enum):
    simple = "simple"
    agentic = "agentic"


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class User(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "users"

    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), default="")
    role: Mapped[Role] = mapped_column(
        Enum(Role, native_enum=False, length=20), nullable=False, default=Role.student
    )

    evaluations = relationship("HumanEvaluation", back_populates="evaluator")


class Exam(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "exams"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), default="")
    semester: Mapped[str] = mapped_column(String(50), default="")
    academic_year: Mapped[str] = mapped_column(String(20), default="")
    total_marks: Mapped[float] = mapped_column(Float, default=100.0)
    results_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    revaluation_deadline: Mapped[datetime] = mapped_column(DateTime, nullable=True, default=None)
    created_by: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True
    )

    questions = relationship("Question", back_populates="exam", cascade="all, delete-orphan")
    booklets = relationship("Booklet", back_populates="exam", cascade="all, delete-orphan")
    policy_rules = relationship("PolicyRule", back_populates="exam", cascade="all, delete-orphan")
    question_paper_drafts = relationship("QuestionPaperDraft", back_populates="exam", cascade="all, delete-orphan")


class QuestionPaperDraft(UUIDMixin, TimestampMixin, Base):
    """Persisted, professor-reviewable extraction from an uploaded question paper."""
    __tablename__ = "question_paper_drafts"

    exam_id: Mapped[str] = mapped_column(String(36), ForeignKey("exams.id", ondelete="CASCADE"), nullable=False)
    uploaded_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    source_path: Mapped[str] = mapped_column(String(500), nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    extraction_source: Mapped[str] = mapped_column(String(30), nullable=False, default="text")
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    questions_json: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    warnings_json: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="processing")
    processing_error: Mapped[str] = mapped_column(Text, nullable=True, default=None)
    applied_at: Mapped[datetime] = mapped_column(DateTime, nullable=True, default=None)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)

    exam = relationship("Exam", back_populates="question_paper_drafts")


class Question(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "questions"

    exam_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("exams.id", ondelete="CASCADE"), nullable=False
    )
    number: Mapped[str] = mapped_column(String(20), nullable=False)  # e.g. "2(a)"
    text: Mapped[str] = mapped_column(Text, default="")
    parent_question_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("questions.id"), nullable=True
    )
    choice_group: Mapped[str] = mapped_column(String(50), nullable=True)  # e.g. "Q3_OR_Q4"
    max_marks: Mapped[float] = mapped_column(Float, nullable=False, default=10.0)
    position: Mapped[int] = mapped_column(Integer, default=0)
    is_compulsory: Mapped[bool] = mapped_column(Boolean, default=True)
    attempt_rule: Mapped[str] = mapped_column(String(50), nullable=True)  # e.g. "best_2_of_3"

    exam = relationship("Exam", back_populates="questions")
    rubric_criteria = relationship("RubricCriterion", back_populates="question", cascade="all, delete-orphan")
    sub_questions = relationship("Question", backref="parent_question", remote_side="Question.id")


class RubricCriterion(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "rubric_criteria"

    question_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False
    )
    criterion_text: Mapped[str] = mapped_column(Text, nullable=False)
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    position: Mapped[int] = mapped_column(Integer, default=0)

    question = relationship("Question", back_populates="rubric_criteria")


class Booklet(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "booklets"

    exam_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("exams.id", ondelete="CASCADE"), nullable=False
    )
    anonymised_code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    student_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True
    )
    assigned_to: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True
    )
    status: Mapped[BookletStatus] = mapped_column(
        Enum(BookletStatus, native_enum=False, length=20),
        default=BookletStatus.uploaded,
    )
    pdf_path: Mapped[str] = mapped_column(String(500), nullable=True)
    processing_error: Mapped[str] = mapped_column(Text, nullable=True, default=None)

    exam = relationship("Exam", back_populates="booklets")
    pages = relationship("Page", back_populates="booklet", cascade="all, delete-orphan", order_by="Page.page_number")
    evaluations = relationship("HumanEvaluation", back_populates="booklet", cascade="all, delete-orphan")


class Page(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "pages"

    booklet_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("booklets.id", ondelete="CASCADE"), nullable=False
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    image_path: Mapped[str] = mapped_column(String(500), nullable=False)
    width: Mapped[int] = mapped_column(Integer, default=0)
    height: Mapped[int] = mapped_column(Integer, default=0)
    page_role: Mapped[PageRole] = mapped_column(
        Enum(PageRole, native_enum=False, length=20), default=PageRole.answer
    )

    booklet = relationship("Booklet", back_populates="pages")
    regions = relationship("Region", back_populates="page", cascade="all, delete-orphan", order_by="Region.position")


class Region(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "regions"

    page_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("pages.id", ondelete="CASCADE"), nullable=False
    )
    question_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("questions.id"), nullable=True
    )
    bbox_x: Mapped[float] = mapped_column(Float, default=0.0)
    bbox_y: Mapped[float] = mapped_column(Float, default=0.0)
    bbox_w: Mapped[float] = mapped_column(Float, default=1.0)
    bbox_h: Mapped[float] = mapped_column(Float, default=0.5)
    status: Mapped[RegionStatus] = mapped_column(
        Enum(RegionStatus, native_enum=False, length=20), default=RegionStatus.active
    )
    transcribed_text: Mapped[str] = mapped_column(Text, default="")
    corrected_text: Mapped[str] = mapped_column(Text, nullable=True)
    question_label: Mapped[str] = mapped_column(String(20), nullable=True)
    continues_from_region_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("regions.id"), nullable=True
    )
    continues_on_region_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("regions.id"), nullable=True
    )
    position: Mapped[int] = mapped_column(Integer, default=0)

    page = relationship("Page", back_populates="regions")

    @property
    def final_text(self) -> str:
        return self.corrected_text if self.corrected_text is not None else self.transcribed_text


class HumanEvaluation(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "human_evaluations"
    __table_args__ = (
        UniqueConstraint("booklet_id", "question_id", name="uq_human_eval_booklet_question"),
    )

    booklet_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("booklets.id", ondelete="CASCADE"), nullable=False
    )
    question_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("questions.id"), nullable=False
    )
    evaluator_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    marks: Mapped[float] = mapped_column(Numeric(precision=5, scale=1), default=0.0)
    per_criterion_marks: Mapped[Any] = mapped_column(JSON, nullable=True)
    comment: Mapped[str] = mapped_column(Text, default="")
    not_attempted: Mapped[bool] = mapped_column(Boolean, default=False)

    booklet = relationship("Booklet", back_populates="evaluations")
    evaluator = relationship("User", back_populates="evaluations")


class LLMEvidenceScore(UUIDMixin, Base):
    __tablename__ = "llm_evidence_scores"

    region_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("regions.id"), nullable=True
    )
    question_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("questions.id"), nullable=False
    )
    booklet_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("booklets.id", ondelete="CASCADE"), nullable=False
    )
    criterion_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("rubric_criteria.id"), nullable=False
    )
    level: Mapped[EvidenceLevel] = mapped_column(
        Enum(EvidenceLevel, native_enum=False, length=30), nullable=False
    )
    justification: Mapped[str] = mapped_column(Text, default="")
    model_name: Mapped[str] = mapped_column(String(100), default="mock")
    prompt_version: Mapped[str] = mapped_column(String(20), default="v1")
    pipeline_mode: Mapped[PipelineMode] = mapped_column(
        Enum(PipelineMode, native_enum=False, length=20), default=PipelineMode.simple
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )


class PolicyRule(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "policy_rules"

    exam_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("exams.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, default=1)
    rules_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    created_by: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True
    )

    exam = relationship("Exam", back_populates="policy_rules")


class ComputedMark(UUIDMixin, Base):
    __tablename__ = "computed_marks"

    booklet_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("booklets.id", ondelete="CASCADE"), nullable=False
    )
    question_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("questions.id"), nullable=False
    )
    evidence_based_marks: Mapped[float] = mapped_column(Numeric(precision=5, scale=1), default=0.0)
    policy_version: Mapped[int] = mapped_column(Integer, default=1)
    pipeline_mode: Mapped[PipelineMode] = mapped_column(
        Enum(PipelineMode, native_enum=False, length=20), default=PipelineMode.simple
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )


class AuditLog(UUIDMixin, Base):
    __tablename__ = "audit_log"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(50), default="")
    entity_id: Mapped[str] = mapped_column(String(36), default="")
    old_value: Mapped[Any] = mapped_column(JSON, nullable=True)
    new_value: Mapped[Any] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[str] = mapped_column(String(45), default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )


class RevaluationStatus(str, enum.Enum):
    submitted = "submitted"
    under_review = "under_review"
    completed = "completed"


class RevaluationRequest(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "revaluation_requests"

    booklet_id: Mapped[str] = mapped_column(String(36), ForeignKey("booklets.id", ondelete="CASCADE"), nullable=False)
    student_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    question_id: Mapped[str] = mapped_column(String(36), ForeignKey("questions.id"), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[RevaluationStatus] = mapped_column(Enum(RevaluationStatus, native_enum=False, length=20), default=RevaluationStatus.submitted, nullable=False)
    assigned_to: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True, default=None)
    outcome: Mapped[str] = mapped_column(Text, default="")
    resolved_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True, default=None)

    booklet = relationship("Booklet")
    question = relationship("Question")
    student = relationship("User", foreign_keys=[student_id])
    evaluator = relationship("User", foreign_keys=[assigned_to])
    resolver = relationship("User", foreign_keys=[resolved_by])


class UserInvitation(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "user_invitations"
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[Role] = mapped_column(Enum(Role, native_enum=False, length=20), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    accepted_at: Mapped[datetime] = mapped_column(DateTime, nullable=True, default=None)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)


class PasswordResetToken(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "password_reset_tokens"
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    used_at: Mapped[datetime] = mapped_column(DateTime, nullable=True, default=None)
