from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Long = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
Hash = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]

class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

class Domain(StrEnum):
    mathematics = "mathematics"
    algorithms = "algorithms"
    physics = "physics"
    materials = "materials"
    literature = "literature"

class State(StrEnum):
    hypothesized = "hypothesized"
    evaluated = "evaluated"
    supported = "supported"
    disputed = "disputed"
    retracted = "retracted"

class EvidenceKind(StrEnum):
    literature = "literature"
    computation = "computation"
    statistical = "statistical"
    formal_proof_claim = "formal_proof_claim"
    counterexample = "counterexample"

class ResearchIR(Contract):
    schema_version: Literal["1.0"] = "1.0"
    domain: Domain
    objective: Long
    hypothesis: Long
    falsification_criteria: Long
    scope: Long
    constraints: list[Short] = Field(default_factory=list, max_length=30)
    budget_compute_seconds: int = Field(ge=1, le=86400, strict=True)

class CreateResearch(Contract):
    request_id: UUID
    ir: ResearchIR

class Evidence(Contract):
    kind: EvidenceKind
    source: Long
    artifact_sha256: Hash
    method: Long
    result: Literal["supports", "contradicts", "inconclusive"]
    limitations: Long

class AppendEvidence(Contract):
    request_id: UUID
    expected_version: int = Field(ge=1, strict=True)
    evidence: Evidence

class Review(Contract):
    request_id: UUID
    expected_version: int = Field(ge=1, strict=True)
    target: State
    rationale: Long
    evidence_ids: list[UUID] = Field(default_factory=list, max_length=100)

class SubmitJob(Contract):
    request_id: UUID
