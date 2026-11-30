# Reference Repos Index

> Generated from the repos cloned in `D:\vnit\`.
> Each repo was examined: README, source tree, LICENSE, and key source files.

---

## 1. auto-subjective-grader

| Field | Detail |
|-------|--------|
| **What it is** | Multimodal subjective answer-sheet evaluation platform. OCR (EasyOCR, Google Vision AI, Azure Document Intelligence) + semantic evaluation (Sentence-BERT, Gemini on Vertex AI) + diagram/formula scoring + PDF report generation. Streamlit dashboard + FastAPI backend + Next.js web frontend. |
| **License** | **None found** (no LICENSE file). Ideas only — no code reuse. |
| **Relevance** | **HIGH** |
| **Useful examples** | `src/llm_evaluator.py` — Vertex AI Gemini call with structured JSON response schema, retry with backoff for rate-limit errors, component-wise max-marks computation from rubric weights. `src/rubric.json` — per-question rubric with text/diagram/formula weights. `src/pipeline_service.py` — sequential pipeline orchestration. `backend_api/main.py` — FastAPI app with settings. `src/evaluation_core.py` — OCR page loading and base-name normalization. |
| **Key takeaways for ExamCheck** | (1) Structured JSON response schema for LLM grading output. (2) Retry logic pattern for Vertex AI rate limits (`_is_retryable_vertex_error`, `_extract_retry_delay_seconds`). (3) Component-wise rubric weighting (text_weight, diagram_weight, formula_weight → max marks per component). (4) Separation of ideal-answer text vs student text in prompts. |

---

## 2. Edu-Evaluator

| Field | Detail |
|-------|--------|
| **What it is** | AI-powered handwritten answer sheet evaluation. Flask + Streamlit app. Gemini 1.5 Pro for OCR + grading. Tesseract OCR, OpenCV for preprocessing. Published at IEEE PuneCon 2024. |
| **License** | **None found**. Ideas only. |
| **Relevance** | **MEDIUM** |
| **Useful examples** | `app.py` — Flask app structure with Gemini integration. `templates/` — simple teacher UI. `student_scores.csv` — output format for scored data. |
| **Key takeaways for ExamCheck** | (1) Simple end-to-end flow: upload → OCR → grade → CSV export. (2) Validation: 86.5% OCR accuracy on handwritten sheets — sets realistic expectations. (3) Single-file Flask architecture is a counterpoint to our modular FastAPI design. |

---

## 3. GradeMate

| Field | Detail |
|-------|--------|
| **What it is** | Web tool for grading scanned exam PDFs. FastAPI + SQLAlchemy 2.0 (Postgres, Alembic) + React 19 + Tailwind + shadcn/ui. OCR via PaddleOCR-VL (0.9B vision-language model) as a separate service. Well-structured production codebase. |
| **License** | **MIT** (Copyright 2026 luisfilipeap). Safe to learn patterns from; no large code blocks copied. |
| **Relevance** | **HIGH** — closest architectural match to ExamCheck. |
| **Useful examples** | `app/core/storage.py` — file storage with stage/publish/discard pattern for atomic writes. `app/core/pdf.py` — PDF validation (magic bytes, page count) and rendering via pypdfium2. `app/db/base.py` — declarative base with UUID PK and timestamp mixins, naming convention for Alembic. `app/models/ocr_line.py` — OCR line model with original text + corrected_text, bbox as JSONB, `final_text` property, `normalized_text` for LLM proposals. `app/services/ocr_client.py` — adapter pattern wrapping external OCR service with Pydantic validation of responses, scale factor for bbox coordinates. `app/api/errors.py` — constraint-violation → HTTP 409 mapping. `app/schemas/` — Pydantic request/response models separate from ORM. `frontend/` — React + shadcn/ui with per-page components. ER diagram in README. |
| **Key takeaways for ExamCheck** | (1) **Stage/publish/discard** pattern for file writes — file only becomes visible after DB commit. (2) **Relative paths** in DB, resolved against STORAGE_ROOT for portability. (3) **Separate Pydantic transport models** in service adapters — don't trust external contracts. (4) **OCR line model** preserving original + corrected text, never overwriting. (5) **UUID PKs** with server-default gen, timestamp mixins. (6) **Constraint-to-HTTP-error mapping** for clean 409 responses. (7) **Bbox as JSONB** polygon in page pixels with normalisation helper. (8) **PDF validation** pipeline (magic bytes → size → parseable → page count) before storage. (9) **Page rendering** at configurable DPI via pypdfium2. |

---

## 4. llm_assisted_grading

| Field | Detail |
|-------|--------|
| **What it is** | Script-based pipeline for processing scanned bonus tests: scan alignment → OMR metadata extraction → question image cropping → OpenAI batch API grading (multiple iterations) → aggregation → manual-check PDF. |
| **License** | **None found**. Ideas only. |
| **Relevance** | **HIGH** — batch LLM grading with aggregation and traceability. |
| **Useful examples** | `src/config.py` — comprehensive pipeline configuration (ROI definitions, corner marker detection params, OCR grid params, batch API settings including model, reasoning effort, iterations). `src/step_01_process_bonus_test.py` — scan alignment with corner detection + fallback to manual clicking. `src/step_02_create_batches.py` — JSONL batch creation for OpenAI Batch API. `src/step_03_evaluate_batches.py` — batch download, result parsing, multi-iteration aggregation (max/mean/median/min). `src/step_04_create_manual_check_pdf.py` — PDF generation with unsupervised review flags. `run_manifests/` — per-run JSON manifests linking all artifacts. `BONUS_TEST_TEMPLATE_QUESTIONS.xlsx` — question/solution/grading key. |
| **Key takeaways for ExamCheck** | (1) **Multi-iteration LLM grading** with configurable aggregation strategy — robust scoring. (2) **Run manifest pattern** — JSON file per run linking all produced artifacts for traceability. (3) **Anonymized student IDs** with mapping file — directly relevant to our blind evaluation requirement. (4) **Unsupervised review flags** — computed from result variability across iterations. (5) **OpenAI Batch API pattern** — JSONL creation, batch submission, completion polling, download. (6) **A4 ROI definitions** (y1, y2, x1, x2) for region extraction on scanned pages. (7) **Corner marker alignment** with auto-detection + manual fallback. |

---

## 5. NeuroGrade

| Field | Detail |
|-------|--------|
| **What it is** | Automated grading system for handwritten answers using Surya (text detection) + TrOCR (handwritten text recognition) + Gemini API (grading). Streamlit app. |
| **License** | **None found**. Ideas only. |
| **Relevance** | **MEDIUM** |
| **Useful examples** | `grading.py` — Gemini API integration with structured prompt template ("GRADE : ... FEEDBACK : ..."). `dectections.py` / `segmentations.py` — text region detection and segmentation. `apps.py` — Streamlit UI for upload → extract → segment → grade workflow. `images/` — sample handwritten answer images for testing. |
| **Key takeaways for ExamCheck** | (1) **Simple LLM grading prompt pattern** — reference answer + candidate answer → grade + feedback. (2) **Detection → segmentation → OCR → grade** pipeline matches our 4-stage model. (3) **Sample handwritten images** could inform our seed data format. (4) **API key hardcoded** in `grading.py` is an anti-pattern we avoid via LLMProvider interface. |

---

## 6. TeleOCR

| Field | Detail |
|-------|--------|
| **What it is** | Lightweight (~1.2B params) open-source Vision-Language Model for document parsing. Handles both digital and camera-captured documents. SOTA on OmniDocBench, Wild_OmniDocBench, PureDocBench, etc. Uses Multi-node Consensus Voting, geometry-aware modeling, progressive 4-stage training. |
| **License** | Apache-2.0 (in YAML frontmatter). Safe to reference. |
| **Relevance** | **MEDIUM** — relevant as a future OCR/region-detection backend, not for v1. |
| **Useful examples** | `README.md` — comprehensive benchmark tables for document parsing models. Quick-start code for text/table/formula/layout inference. `modeling_naviocr.py` — model implementation. `preprocessor_config.json` — image preprocessing config. OTSL table parsing code in README. |
| **Key takeaways for ExamCheck** | (1) **Layout analysis output** (bbox + content type labels like text, table, equation) aligns with our RegionDetector interface. (2) **Normalized bbox format** for detected regions. (3) **Content-Structure Decoupled Learning** — separate text vs structural element handling. (4) **Benchmark methodology** — useful reference when we build our Phase 5 comparison script. (5) This is a potential real RegionDetector implementation for a future phase. |

---

## Summary Relevance Matrix

| Repo | Relevance | Primary value |
|------|-----------|---------------|
| auto-subjective-grader | **HIGH** | LLM grading prompt design, Vertex AI retry logic, rubric weighting |
| GradeMate | **HIGH** | Backend architecture (FastAPI + SQLAlchemy + file storage), OCR adapter, PDF pipeline |
| llm_assisted_grading | **HIGH** | Batch LLM grading, anonymization, multi-iteration aggregation, run manifests |
| NeuroGrade | MEDIUM | Simple detection→OCR→grade pipeline, Gemini prompt patterns |
| Edu-Evaluator | MEDIUM | End-to-end grading flow validation, realistic OCR accuracy expectations |
| TeleOCR | MEDIUM | Future RegionDetector backend, layout analysis output format, benchmarking methodology |

---

## Note on Missing Repos

The original spec mentioned AutoGen, CrewAI, multi-agent LLM survey-papers, and awesome-multi-agent-papers repos. **These were not found** in `D:\vnit\`. The repos present are all exam-grading specific. For Phase 5 (agentic pipeline), we will:
- Install CrewAI and AutoGen via pip when needed
- Consult their official documentation and examples instead
- Document chosen agent patterns in `docs/ARCHITECTURE.md`

If you have these repos elsewhere, please share the path and I will add them to this index.
