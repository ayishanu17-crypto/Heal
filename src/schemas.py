from typing import List, Literal, Optional
# pyrefly: ignore[missing-import]
from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    evidence_id: str = Field(description="Short ID like EV-1, EV-2")
    source_tool: str = Field(description="Read-only tool that retrieved this evidence")
    reference: str = Field(description="File, log timestamp, commit SHA, or metric key")
    excerpt: str = Field(description="Exact masked/sanitized snippet retrieved")


class Hypothesis(BaseModel):
    hypothesis_id: str
    description: str
    status: Literal["confirmed", "rejected", "inconclusive"]
    supporting_evidence_ids: List[str] = Field(default_factory=list)
    reasoning: str


class TimelineEvent(BaseModel):
    timestamp: str
    component: str
    event: str
    evidence_id: str


class DependencyTrace(BaseModel):
    origin_component: str
    upstream_dependencies: List[str] = Field(default_factory=list)
    downstream_blast_radius: List[str] = Field(default_factory=list)


class DiagnosisReport(BaseModel):
    # 1. Incident ID and summary
    incident_id: str
    summary: str
    is_false_alarm: bool = False

    # 2. Initial abnormal signal
    initial_signal: str

    # 3. Classification and severity (with justification)
    failure_class: str
    severity: Literal["P1", "P2", "P3", "P4", "NONE"]
    severity_justification: str

    # 4. Affected platform components
    affected_components: List[str]
    first_affected_component: str

    # 5. Investigation activities
    investigation_steps: List[str]

    # 6. Retrieved evidence and references
    evidence: List[EvidenceItem]

    # 7. Incident timeline
    timeline: List[TimelineEvent]

    # 8. Evaluated failure hypotheses
    hypotheses: List[Hypothesis]

    # 9. Upstream and downstream dependencies
    dependencies: DependencyTrace

    # 10. Identified root cause and causal chain
    symptom: str
    root_cause: str
    causal_chain: List[str]

    # 11. Confidence assessment
    confidence_level: Literal["HIGH", "MEDIUM", "LOW"]
    confidence_score: float = Field(ge=0.0, le=1.0)
    confidence_rationale: str

    # 12. Missing evidence and limitations
    missing_evidence: List[str] = Field(default_factory=list)
    security_flags: List[str] = Field(default_factory=list)