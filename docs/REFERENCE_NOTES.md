# Reference Notes

> Design decisions informed by the reference repos.
> Updated as each phase is built.

---

## Phase 0 decisions

### File storage: stage/publish/discard pattern
**Source:** GradeMate `app/core/storage.py`
**Decision:** Our `StorageService` will use the same atomic-write pattern — write to a `.part` temp file first, only move into place after the DB transaction commits. This prevents orphaned files if the DB write fails.

### PDF validation pipeline
**Source:** GradeMate `app/core/pdf.py`
**Decision:** Validate PDFs with magic-bytes check → size limit → page count extraction → render test, before storing. Use PyMuPDF (fitz) instead of pypdfium2 since the spec requires it.

### Database base classes
**Source:** GradeMate `app/db/base.py`
**Decision:** UUID primary keys with `uuid4` default (SQLite-compatible, no `gen_random_uuid()`), timestamp mixin with `created_at` and `updated_at`. Naming convention for constraints.

### OCR line preservation
**Source:** GradeMate `app/models/ocr_line.py`
**Decision:** Our `Region` model stores both `transcribed_text` (from LLM/OCR) and `corrected_text` (from evaluator), never overwriting the original. The `final_text` property returns the correction if present.

### Rubric structure
**Source:** auto-subjective-grader `src/rubric.json`
**Decision:** Our rubric model uses per-criterion weights rather than component weights (text/diagram/formula). Our evidence scores are categorical (fully_met/partially_met/etc.) not numeric, as per spec.

### LLM provider pattern
**Source:** auto-subjective-grader `src/llm_evaluator.py` (Vertex AI with retry)
**Decision:** Abstract `LLMProvider` interface with `MockProvider` default. Retry logic pattern adapted from auto-subjective-grader's `_is_retryable_vertex_error` and backoff.

### Anonymisation
**Source:** llm_assisted_grading `src/config.py` + anonymization mapping
**Decision:** Booklets identified by anonymised code only. Roll-number mapping stored separately, accessible only to Professors.

### Pipeline traceability
**Source:** llm_assisted_grading run_manifests pattern
**Decision:** Store `model_name` and `prompt_version` with every LLM output row. Use `pipeline_mode` column to track simple vs agentic.

---

*More entries will be added as phases progress.*
