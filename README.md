# ExamCheck — Long-Answer Exam Grading Platform

> **A specialized platform for grading Indian university handwritten answer booklets with a silent LLM evidence collection pipeline.**

ExamCheck addresses the unique requirements of Indian university examinations:
- **Blind evaluation**: Evaluators grade scripts identified only by an anonymised barcode / booklet code (e.g. `BK-4A8F91`), never student names or roll numbers.
- **Indian marking conventions**: Sub-parts (`Q2(a)`, `Q2(b)`), internal choice groups (`Q3 OR Q4`), "attempt best-2-of-3", half-mark (0.5) step increments, and total marks written in figures and Indian English words (e.g. *"Forty-two and a half"*).
- **Silent data collection (v1)**: Human evaluators grade in the UI. In the backend, a background LLM pipeline generates evidence scores for the same answers. Evaluators never see or get influenced by LLM output. Both sets of marks are stored side-by-side for model fine-tuning.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.11+, FastAPI, SQLAlchemy 2.0, Pydantic v2, PyMuPDF (fitz) |
| **Database** | SQLite for development (PostgreSQL-ready with UUID primary keys & JSON columns) |
| **Frontend** | SvelteKit (Svelte 5 runes, TypeScript), Tailwind CSS |
| **OCR & Vision** | PaddleOCR text detection/recognition with local Ollama vision classification |
| **LLM Layer** | Local Ollama `gemma4:12b` for evidence scoring and page/region review (mock provider remains an opt-in development fallback) |
| **PDF Engine** | PyMuPDF rasterises scanned multi-page PDFs to PNG images at 150 DPI |

---

## 4-Stage Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────┐
│ 1. Scan & Admissibility                                     │
│    - PaddleOCR extracts text lines and bounding boxes       │
│    - Ollama vision classifies page role and line admissibility│
│    - Unclear classifications are flagged for human review   │
│    - Rough-work pages excluded from evaluation              │
└──────────────────────────────┬──────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│ 2. Evidence Scoring (LLM, Hidden)                           │
│    - Evaluates student response per rubric criterion        │
│    - Outputs hard evidence levels (NOT marks):              │
│      fully_met | partially_met | present_but_unexplained   │
│      | not_met + 1-line justification                       │
└──────────────────────────────┬──────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│ 3. Policy Rules Engine (Deterministic Code, NOT LLM)         │
│    - Translates evidence levels into marks                  │
│    - Applies leniency, partial-credit ranges, choice groups │
│    - Rounds to half-mark (0.5) increments                   │
└──────────────────────────────┬──────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│ 4. Final Marks Storage                                      │
│    - Stored in separate computed_marks table alongside      │
│      human evaluations for future ML benchmarking           │
└─────────────────────────────────────────────────────────────┘
```

---

## Roles & Access Control (Server-Enforced)

| Role | Permissions |
|---|---|
| **Student** | Read-only view of own booklet, final marks, and annotated script. Cannot access other students or any LLM data. |
| **TA (Evaluator)** | Grades assigned anonymised booklets, enters marks and comments. **Forbidden (403) from accessing LLM evidence data or research endpoints.** |
| **Professor** | Full access: creates exams, rubrics, policy rules, uploads PDF booklets, accesses paired datasets, exports CSV/JSON. |

---

## Quick Start & Running Locally

### 1. Backend Setup & Run

```bash
cd backend

# Use Python 3.12: PaddlePaddle wheels are not available for the current
# system Python 3.14 on this machine.
uv venv .venv --python 3.12
uv pip install --python .venv/Scripts/python.exe -r requirements.txt --extra-index-url https://www.paddlepaddle.org.cn/packages/stable/cpu/

# Local Ollama remains available with: LLM_PROVIDER=ollama, LLM_MODEL=gemma4:12b.
# To use Groq, copy backend/.env.example to backend/.env and set GROQ_API_KEY.
# Groq scoring sends only per-question OCR text, the question, and its rubric;
# PDFs and page images stay local. OCR_PROVIDER=paddle keeps OCR local.
# Set LLM_PROVIDER=mock only for an explicitly mocked demo run.

# Run the backend API server on port 8000
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The database `examcheck.db` is automatically created and seeded on startup with:
- **Demo Users**:
  - `prof_demo` / `prof123` (Professor)
  - `ta_demo` / `ta123` (Teaching Assistant)
  - `student_demo` / `student123` (Student)
  - `prof_demo_2`, `prof_demo_3` / `prof123` (additional professor accounts)
  - `ta_demo_2`, `ta_demo_3` / `ta123` (additional evaluator accounts)
  - `student_demo_2`, `student_demo_3` / `student123` (additional student accounts)
- **Sample Indian University Exam**:
  - *CS301: Data Structures and Algorithms* (70 marks) with subparts (`Q2(a)`, `Q2(b)`, `Q2(c)`), internal choice (`Q3 OR Q4`), rubrics, policy rules, and two sample booklets.
  - *MATH204: Probability and Statistics* (20 marks) with 10 rendered, locked booklets and published results. The CS301 exam has additional scripts across uploaded, processing, ready, grading, and submitted states. Every added sample booklet has rendered cover and answer pages.

Demo accounts are development-only fixtures. The seed routine is additive and idempotent: it can expand an existing seeded database without duplicating the extra users, exam, or booklets.

Interactive API documentation is available at **http://localhost:8000/docs**.

### 2. Frontend Setup & Run

```bash
cd frontend

# Install dependencies (already installed)
pnpm install

# Start Vite dev server on port 5173
pnpm run dev
```

Open your browser at **http://localhost:5173**.

---

## Running the Automated Test Suite

Run the full pytest suite:

```bash
$env:PYTHONPATH="backend"
pytest backend/tests/test_api.py -v
```

### Verified Test Cases:
1. `test_marks_to_words`: Converts marks to Indian English words (`42` → *"Forty-two"*, `42.5` → *"Forty-two and a half"*).
2. `test_ta_forbidden_from_research_endpoints`: Proves that TA tokens receive `403 Forbidden` across all research endpoints.
3. `test_student_forbidden_from_research_endpoints`: Proves that Student tokens receive `403 Forbidden`.
4. `test_professor_can_access_research`: Confirms Professor token receives `200 OK` and accesses the paired dataset.
5. `test_grading_workspace_never_leaks_llm_data`: Guarantees the grading endpoint payload contains zero LLM scoring fields.
6. `test_marks_validation_rules`: Enforces maximum marks check and half-mark (0.5) step increments.
7. `test_marks_summary_in_figures_and_words`: Verifies the front-page marks grid output.
8. `test_student_read_only_access`: Confirms students can only view their own graded script.

---

## Current Implementation and Limits

| Component | Status | Details |
|---|---|---|
| **Database & ORM** | **REAL** | 12 full SQLAlchemy models, relationships, cascades, SQLite/PostgreSQL support. |
| **Server-side RBAC** | **REAL** | JWT authentication, role checks on every endpoint, strict 403 enforcement. |
| **Grading Workspace UI** | **REAL** | Interactive 2-pane resizable layout, SVG normalized bbox tracking, zoom/pan, thumbnail strip, keyboard shortcuts, marks grid in words. |
| **PDF Rendering** | **REAL** | PyMuPDF converts multi-page PDFs to PNG images at 150 DPI. |
| **Policy Engine** | **REAL** | Deterministic conversion uses rubric weights, exam-level evidence fractions/leniency, and per-question leniency overrides. Professor changes are versioned and affect new processing runs. |
| **LLM Provider** | **CONFIGURABLE** | Ollama runs locally, or Groq can score OCR text against a question rubric. Groq receives only per-question OCR text and rubric data—never a PDF or page image. The grader UI does not display AI scores. `LLM_PROVIDER=mock` is available only for a clearly mocked run. |
| **Text and Region OCR** | **REAL** | PaddleOCR extracts text lines and bounding boxes. Low-confidence lines are marked uninterpretable. |
| **Page and Cross-out Classification** | **MODEL-ASSISTED** | Local vision classifies page roles and line admissibility; uncertain lines should be reviewed by a human. This has not been validated against a representative benchmark of real exam scans. |
| **Cross-page continuation** | **BEST-EFFORT** | Question labels, previous-page context, and continuation flags are used to associate regions across adjacent answer pages. Ambiguous handwriting can still require correction. |

The selected LLM provider must be configured before uploads can produce real evidence scores. Evidence scoring runs asynchronously after OCR so evaluators can begin grading without waiting for it. AI evidence and policy-computed marks are stored separately from the official human marks and are not shown in the grading workspace.

---

## Keyboard Shortcuts

- **Ctrl + Enter**: Save marks and advance to next question
- **↓ / ↑**: Next / Previous question
- **→ / ←**: Next / Previous scanned page
- **N**: Toggle "Not Attempted" (sets marks to 0)
- **Shift + Mouse Drag**: Pan scanned page image
- **?**: Toggle keyboard shortcuts help overlay
