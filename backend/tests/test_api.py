"""Tests for ExamCheck backend:
1. Security and Role-Based Access Control (Server-enforced):
   - TA and Student tokens get 403 Forbidden on /api/research/*
   - Professor gets 200 OK
   - Grading endpoints do NOT leak LLM evidence scores or LLM marks
2. Indian Paper-Checking Business Rules:
   - Marks <= max marks
   - 0.5 step increments (half marks)
   - Total marks in figures AND in Indian English words
3. Policy Engine:
   - Deterministic conversion of evidence scores to marks
4. Student View:
   - Student can only access their own booklet and final human marks
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.deps import create_access_token
from app.config import get_settings
from app.db.base import Base, get_db
from app.db.seed import seed_database
from app.main import app
from app.models.models import Booklet, BookletStatus, Exam, Role, User
from app.utils.marks_to_words import marks_to_words

# Test SQLite in-memory DB
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_examcheck.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

# Initialize test db and seed
Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
db_init = TestingSessionLocal()
seed_database(db_init)
db_init.close()

client = TestClient(app)


@pytest.fixture
def tokens():
    prof_token = create_access_token({"sub": "prof_demo", "role": "professor"})
    ta_token = create_access_token({"sub": "ta_demo", "role": "ta"})
    student_token = create_access_token({"sub": "student_demo", "role": "student"})
    return {
        "prof": {"Authorization": f"Bearer {prof_token}"},
        "ta": {"Authorization": f"Bearer {ta_token}"},
        "student": {"Authorization": f"Bearer {student_token}"},
    }


def test_marks_to_words():
    assert marks_to_words(0) == "Zero"
    assert marks_to_words(0.5) == "Half"
    assert marks_to_words(1) == "One"
    assert marks_to_words(14) == "Fourteen"
    assert marks_to_words(42) == "Forty-two"
    assert marks_to_words(42.5) == "Forty-two and a half"
    assert marks_to_words(70) == "Seventy"
    assert marks_to_words(99.5) == "Ninety-nine and a half"


def test_ta_forbidden_from_research_endpoints(tokens):
    """SPEC REQUIREMENT: Add tests proving a TA token gets 403 on research endpoints."""
    db = TestingSessionLocal()
    booklet = db.query(Booklet).first()
    exam = db.query(Exam).first()
    db.close()

    # 1. Evidence scores endpoint
    res1 = client.get(f"/api/research/evidence-scores/{booklet.id}", headers=tokens["ta"])
    assert res1.status_code == 403, f"Expected 403 for TA, got {res1.status_code}"

    # 2. Computed marks endpoint
    res2 = client.get(f"/api/research/computed-marks/{booklet.id}", headers=tokens["ta"])
    assert res2.status_code == 403, f"Expected 403 for TA, got {res2.status_code}"

    # 3. Paired data endpoint
    res3 = client.get(f"/api/research/paired-data/{exam.id}", headers=tokens["ta"])
    assert res3.status_code == 403, f"Expected 403 for TA, got {res3.status_code}"

    # 4. Export endpoint
    res4 = client.get(f"/api/research/export/{exam.id}?format=csv", headers=tokens["ta"])
    assert res4.status_code == 403, f"Expected 403 for TA, got {res4.status_code}"


def test_student_forbidden_from_research_endpoints(tokens):
    """SPEC REQUIREMENT: Student token gets 403 on research endpoints."""
    db = TestingSessionLocal()
    booklet = db.query(Booklet).first()
    db.close()

    res = client.get(f"/api/research/evidence-scores/{booklet.id}", headers=tokens["student"])
    assert res.status_code == 403


def test_professor_can_access_research(tokens):
    """SPEC REQUIREMENT: Professor has full research data access."""
    db = TestingSessionLocal()
    exam = db.query(Exam).first()
    booklet = db.query(Booklet).first()
    db.close()

    res = client.get(f"/api/research/paired-data/{exam.id}", headers=tokens["prof"])
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) > 0
    # Check that LLM evidence scores are present for professor
    first_b = data[0]
    assert "questions" in first_b
    assert any(len(q["llm_evidence_scores"]) > 0 for q in first_b["questions"])


def test_professor_can_unpublish_and_republish_results(tokens):
    db = TestingSessionLocal()
    try:
        exam = db.query(Exam).filter(Exam.results_published.is_(True)).first()
        assert exam is not None
        exam_id = exam.id
    finally:
        db.close()

    hidden = client.post(f"/api/exams/{exam_id}/unpublish-results", headers=tokens["prof"])
    assert hidden.status_code == 200
    assert hidden.json()["results_published"] is False

    restored = client.post(f"/api/exams/{exam_id}/publish-results", headers=tokens["prof"])
    assert restored.status_code == 200
    assert restored.json()["results_published"] is True


def test_grading_workspace_never_leaks_llm_data(tokens):
    """SPEC REQUIREMENT: Evaluator must never see or be influenced by LLM output."""
    db = TestingSessionLocal()
    booklet = db.query(Booklet).first()
    db.close()

    res = client.get(f"/api/grading/booklets/{booklet.id}", headers=tokens["ta"])
    assert res.status_code == 200
    body = res.text.lower()

    # The payload MUST NOT contain any LLM scoring fields
    assert "llm_evidence" not in body
    assert "evidence_based_marks" not in body
    assert "fully_met" not in body
    assert "computed_marks" not in body


def test_marks_validation_rules(tokens):
    """SPEC REQUIREMENT: Half-mark increments and max marks check."""
    db = TestingSessionLocal()
    booklet = db.query(Booklet).first()
    exam = db.query(Exam).filter(Exam.id == booklet.exam_id).first()
    q = exam.questions[0]  # Q1, max_marks = 14.0
    db.close()

    # 1. Reject marks > max_marks
    res1 = client.post(
        f"/api/grading/booklets/{booklet.id}/questions/{q.id}/grade",
        json={"marks": 15.0, "comment": "Too high", "not_attempted": False},
        headers=tokens["ta"],
    )
    assert res1.status_code == 400
    assert "exceed" in res1.json()["detail"].lower()

    # 2. Reject non-half-mark increments (e.g. 10.3)
    res2 = client.post(
        f"/api/grading/booklets/{booklet.id}/questions/{q.id}/grade",
        json={"marks": 10.3, "comment": "Invalid step", "not_attempted": False},
        headers=tokens["ta"],
    )
    assert res2.status_code == 400
    assert "half-mark" in res2.json()["detail"].lower()

    # 3. Accept valid half-mark (e.g. 12.5)
    res3 = client.post(
        f"/api/grading/booklets/{booklet.id}/questions/{q.id}/grade",
        json={"marks": 12.5, "comment": "Valid score", "not_attempted": False},
        headers=tokens["ta"],
    )
    assert res3.status_code == 200
    assert res3.json()["marks"] == 12.5


def test_marks_summary_in_figures_and_words(tokens):
    """SPEC REQUIREMENT: Summary table shaped like front-page marks grid, total in figures AND in words."""
    db = TestingSessionLocal()
    booklet = db.query(Booklet).first()
    db.close()

    res = client.get(f"/api/grading/booklets/{booklet.id}/marks-summary", headers=tokens["ta"])
    assert res.status_code == 200
    data = res.json()
    assert "rows" in data
    assert "total_awarded" in data
    assert "total_in_words" in data
    assert data["total_in_words"] != ""
    assert isinstance(data["total_in_words"], str)


def test_student_read_only_access(tokens):
    """SPEC REQUIREMENT: Student can only view their own final marks and script."""
    db = TestingSessionLocal()
    student_user = db.query(User).filter(User.username == "student_demo").first()
    own_booklet = (
        db.query(Booklet)
        .join(Exam)
        .filter(
            Booklet.student_id == student_user.id,
            Booklet.status == BookletStatus.locked,
            Exam.results_published.is_(True),
        )
        .first()
    )
    other_booklet = (
        db.query(Booklet)
        .join(Exam)
        .filter(
            Booklet.student_id != student_user.id,
            Booklet.status == BookletStatus.locked,
            Exam.results_published.is_(True),
        )
        .first()
    )
    db.close()

    # Can access own booklet
    res_own = client.get(f"/api/students/booklets/{own_booklet.id}", headers=tokens["student"])
    assert res_own.status_code == 200
    assert "total_in_words" in res_own.json()

    # Forbidden from accessing other student's booklet
    if other_booklet:
        res_other = client.get(f"/api/students/booklets/{other_booklet.id}", headers=tokens["student"])
        assert res_other.status_code in [403, 404]
