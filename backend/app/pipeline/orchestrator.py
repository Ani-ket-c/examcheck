"""Pipeline orchestrator — dispatches to simple or agentic stages.

Reads PIPELINE_MODE from settings. If agentic fails, falls back to simple.
"""

from __future__ import annotations
import logging
from threading import Lock
from app.config import get_settings
from app.providers.llm_provider import GroqProvider, MockProvider, MockRegionDetector, OllamaProvider
from app.providers.paddle_ocr import PaddleRegionDetector
from app.pipeline.simple.stages import SimpleScanStage, SimpleEvidenceStage, SimplePolicyStage
from app.pipeline.interfaces import ScanResult, EvidenceScoreResult, ComputedMarkResult

logger = logging.getLogger(__name__)
_region_detector_lock = Lock()
_region_detectors = {}


def get_llm_provider():
    """Get the configured LLM provider."""
    settings = get_settings()
    if settings.llm_provider == "mock":
        return MockProvider()
    if settings.llm_provider == "ollama":
        return OllamaProvider(
            base_url=settings.ollama_base_url,
            model=settings.llm_model,
            timeout_seconds=settings.ollama_timeout_seconds,
            num_gpu=settings.ollama_num_gpu,
        )
    if settings.llm_provider == "groq":
        return GroqProvider(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            base_url=settings.groq_base_url,
            timeout_seconds=settings.groq_timeout_seconds,
        )
    raise ValueError(f"Unsupported LLM_PROVIDER: {settings.llm_provider}")


def get_region_detector():
    """Get the process-local detector so Paddle models load only once."""
    settings = get_settings()
    provider = settings.ocr_provider
    with _region_detector_lock:
        if provider not in _region_detectors:
            if provider == "mock":
                _region_detectors[provider] = MockRegionDetector()
            elif provider == "paddle":
                _region_detectors[provider] = PaddleRegionDetector()
            else:
                raise ValueError(f"Unsupported OCR_PROVIDER: {provider}")
        return _region_detectors[provider]


class PipelineOrchestrator:
    """Runs the full 4-stage pipeline for a booklet."""

    def __init__(self):
        settings = get_settings()
        self.mode = settings.pipeline_mode
        self.llm = get_llm_provider()
        self.detector = get_region_detector()

    def run_scan(self, booklet_id: str, page_image_paths: list[dict]) -> ScanResult:
        if self.mode == "agentic":
            try:
                return self._run_agentic_scan(booklet_id, page_image_paths)
            except Exception as e:
                logger.warning(f"Agentic scan failed, falling back to simple: {e}")
        return SimpleScanStage(self.detector, self.llm).run(booklet_id, page_image_paths)

    def run_evidence(
        self, booklet_id: str, regions: list[dict],
        criteria: list[dict], questions: list[dict]
    ) -> EvidenceScoreResult:
        if self.mode == "agentic":
            try:
                return self._run_agentic_evidence(booklet_id, regions, criteria, questions)
            except Exception as e:
                logger.warning(f"Agentic evidence failed, falling back to simple: {e}")
        return SimpleEvidenceStage(self.llm).run(booklet_id, regions, criteria, questions)

    def run_policy(
        self, evidence_scores: list[dict], policy_rules: dict, questions: list[dict]
    ) -> ComputedMarkResult:
        # Policy is ALWAYS deterministic code, never an LLM
        return SimplePolicyStage().run(evidence_scores, policy_rules, questions)

    # Phase 5 stubs — agentic implementations
    def _run_agentic_scan(self, booklet_id, page_image_paths):
        raise NotImplementedError("Agentic pipeline not yet implemented (Phase 5)")

    def _run_agentic_evidence(self, booklet_id, regions, criteria, questions):
        raise NotImplementedError("Agentic pipeline not yet implemented (Phase 5)")
