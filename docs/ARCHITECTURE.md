# ExamCheck Architecture

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    SvelteKit Frontend                        │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────────────┐  │
│  │  Auth Pages   │  │ Prof Setup   │  │ Grading Workspace │  │
│  │  Login/Roles  │  │ Exam/Rubric  │  │  Doc + Dashboard  │  │
│  └──────┬───────┘  └──────┬───────┘  └────────┬──────────┘  │
│         └─────────────────┴───────────────────┘              │
│                           │ REST API                         │
└───────────────────────────┼─────────────────────────────────┘
                            │
┌───────────────────────────┼─────────────────────────────────┐
│                    FastAPI Backend                            │
│  ┌────────────┐  ┌────────┴───────┐  ┌────────────────────┐ │
│  │ Auth/RBAC  │  │  API Routers   │  │ Research Router    │ │
│  │ Middleware │  │  (TA, Prof)    │  │ (Prof-only, LLM)   │ │
│  └────────────┘  └────────┬───────┘  └─────────┬──────────┘ │
│                           │                     │            │
│  ┌────────────────────────┴─────────────────────┘          │ │
│  │              Pipeline Orchestrator                       │ │
│  │  ┌─────────────────────────────────────────────┐        │ │
│  │  │ StageRunner interface (swappable per mode)   │        │ │
│  │  │  ┌──────────┐ ┌──────────┐ ┌──────────────┐ │        │ │
│  │  │  │ Stage 1   │ │ Stage 2  │ │ Stage 3      │ │        │ │
│  │  │  │ Scan/     │ │ Evidence │ │ Policy Rules │ │        │ │
│  │  │  │ Admiss.   │ │ Score    │ │ (determin.)  │ │        │ │
│  │  │  └──────────┘ └──────────┘ └──────────────┘ │        │ │
│  │  │  ┌──────────┐                                │        │ │
│  │  │  │ Stage 4   │                                │        │ │
│  │  │  │ Final     │                                │        │ │
│  │  │  │ Marks     │                                │        │ │
│  │  │  └──────────┘                                │        │ │
│  │  └─────────────────────────────────────────────┘        │ │
│  └──────────────────────────┬──────────────────────────────┘ │
│                             │                                │
│  ┌──────────────────────────┴──────────────────────────────┐ │
│  │            Provider Interfaces                           │ │
│  │  ┌───────────────┐  ┌──────────────────┐                │ │
│  │  │ LLMProvider   │  │ RegionDetector   │                │ │
│  │  │ ├ Mock        │  │ ├ LLMVision      │                │ │
│  │  │ └ Real (env)  │  │ └ (future OCR)   │                │ │
│  │  └───────────────┘  └──────────────────┘                │ │
│  └─────────────────────────────────────────────────────────┘ │
│                             │                                │
│  ┌──────────────────────────┴──────────────────────────────┐ │
│  │       SQLAlchemy ORM + SQLite (Postgres-ready)          │ │
│  │  Users, Exams, Questions, Rubric, Booklets, Pages,      │ │
│  │  Regions, HumanEvals, LLMEvidence, PolicyRules,         │ │
│  │  ComputedMarks, AuditLog                                │ │
│  └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

## Pipeline Mode Architecture

### Design Principle: Swappable Stages

Every pipeline stage is defined as a **protocol** (Python `Protocol` class):

```python
class ScanStage(Protocol):
    def run(self, booklet_id: str, pages: list[PageImage]) -> ScanResult: ...

class EvidenceStage(Protocol):
    def run(self, regions: list[Region], rubric: list[Criterion]) -> list[EvidenceScore]: ...

class PolicyStage(Protocol):
    def run(self, evidence: list[EvidenceScore], rules: PolicyRules) -> list[ComputedMark]: ...
```

### PIPELINE_MODE=simple (Phase 3)

- One function per stage, called sequentially
- One LLM call per stage (scan uses LLM vision, evidence uses LLM text)
- Policy is always deterministic code, never LLM
- Errors caught and logged, never shown to evaluator

### PIPELINE_MODE=agentic (Phase 5)

- Same interfaces, same data flow
- Stages become agents (CrewAI first, AutoGen if needed):
  - **RegionAgent** → Stage 1 (OCR/region classification)
  - **RubricAgent** → Structures rubric criteria per question
  - **GraderAgent** → Stage 2 (evidence scoring)
  - **ReviewerAgent** → Validates schema, consistency, confidence
- Policy remains deterministic code
- Automatic fallback to simple mode on failure/timeout

## Agent Patterns Chosen (for Phase 5)

Since the multi-agent survey/awesome-papers repos are not available locally, patterns are
drawn from CrewAI and AutoGen official documentation:

1. **Sequential pipeline** (not debate/discussion): Each agent has a distinct role in a
   linear pipeline. This matches our 4-stage model.
2. **Reviewer/critic pattern**: The ReviewerAgent validates GraderAgent output for schema
   compliance, confidence thresholds, and cross-question consistency.
3. **Reflection pattern**: If ReviewerAgent flags low confidence, the GraderAgent can
   re-attempt with additional context (e.g., surrounding regions, question context).
4. **Structured output enforcement**: All agents must return Pydantic-validated output.
   Schema violations trigger automatic retry (up to 2 attempts) before fallback.

## Data Isolation for Blind Evaluation

```
┌─────────────────────────────────────────┐
│          Evaluator-visible tables        │
│  booklets, pages, regions,              │
│  human_evaluations                      │
│  (served by /api/grading/* endpoints)   │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│          Research-only tables            │
│  llm_evidence_scores, computed_marks    │
│  (served by /api/research/* endpoints)  │
│  (Professor/Admin role only)            │
│  (403 for TA/Student tokens)            │
└─────────────────────────────────────────┘
```

## Role-Based Access Control

| Resource | Student | TA | Professor |
|----------|---------|-----|-----------|
| Own final marks | READ | — | — |
| Grade booklets | — | WRITE | WRITE |
| Exam setup | — | — | FULL |
| Rubric/Policy | — | — | FULL |
| LLM evidence | ✗ | ✗ | READ |
| Data export | ✗ | ✗ | FULL |
| User management | ✗ | ✗ | FULL |
