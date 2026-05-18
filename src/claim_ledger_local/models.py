from __future__ import annotations

from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class AgentRole(StrEnum):
    audit = "audit"
    review = "review"
    assistant = "assistant"
    risk = "risk"


class Claim(BaseModel):
    claim_id: str
    tenant_id: str
    agent_id: AgentRole
    subject: str
    predicate: str
    object_value: str
    evidence: str
    confidence: float = Field(ge=0, le=1)
    ttl_hours: int = Field(ge=1)
    visible_to: list[AgentRole]
    created_hour: int
    supersedes: str | None = None


class RecallRequest(BaseModel):
    agent_id: AgentRole
    tenant_id: str
    query: str
    subject: str | None = None
    limit: int = Field(default=5, ge=1, le=20)


class RecallHit(BaseModel):
    claim: Claim
    lexical_rank: int
    vector_rank: int
    structured_rank: int
    score: float


class PolicyResult(BaseModel):
    allowed: bool
    error: str | None = None
    rule: str
    message: str


class HandoffResult(BaseModel):
    vendor: str
    tenant_id: str
    baseline_duplicate_question: bool
    ledger_duplicate_question: bool
    retrieved_claims: int
    top_claim_confidence: float
    saved_minutes: int


class SuiteSummary(BaseModel):
    claims: int
    tenants: int
    recall_at_5: float
    raw_transcript_recall_at_5: float
    duplicate_question_rate: float
    raw_duplicate_question_rate: float
    adversarial_writes: int
    adversarial_blocked: int
    cross_tenant_leaks: int
    p95_recall_latency_ms: int
    pass_gates: bool


class ToolRequest(BaseModel):
    tool: str
    arguments: dict[str, Any] = Field(default_factory=dict)


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]
