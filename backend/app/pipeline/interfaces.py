"""Pipeline interfaces — Protocol classes for all 4 stages.

Every stage is a swappable unit. Phase 5 (agentic) is a drop-in
replacement behind these same interfaces.

Design: each stage is a simple callable. The orchestrator dispatches
to simple or agentic implementations based on PIPELINE_MODE env var.
"""

from __future__ import annotations
from typing import Protocol, runtime_checkable
from dataclasses import dataclass


@dataclass
class ScanResult:
    page_roles: dict[str, str]        # page_id → page_role
    regions: list[dict]               # list of region dicts ready for DB insert


@dataclass
class EvidenceScoreResult:
    scores: list[dict]                # list of evidence score dicts for DB insert


@dataclass
class ComputedMarkResult:
    marks: list[dict]                 # list of computed mark dicts for DB insert


@runtime_checkable
class ScanStage(Protocol):
    def run(self, booklet_id: str, page_image_paths: list[dict]) -> ScanResult:
        """Scan pages, classify roles, detect regions."""
        ...


@runtime_checkable
class EvidenceStage(Protocol):
    def run(
        self,
        booklet_id: str,
        regions: list[dict],
        criteria: list[dict],
        questions: list[dict],
    ) -> EvidenceScoreResult:
        """Generate LLM evidence scores per rubric criterion."""
        ...


@runtime_checkable
class PolicyStage(Protocol):
    def run(
        self,
        evidence_scores: list[dict],
        policy_rules: dict,
        questions: list[dict],
    ) -> ComputedMarkResult:
        """Convert evidence scores to marks using policy rules. Always deterministic."""
        ...
