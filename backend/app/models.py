from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


class PatternEvidence(BaseModel):
    pattern_name: str
    evidence: str
    transaction_ids: list[str]


class AgentOutput(BaseModel):
    alert_id: str
    case_id: str
    summary: str
    detected_patterns: list[PatternEvidence]
    risk_explanation: str
    limitations: str
    recommended_next_steps: list[str]
    draft_memo: str
    requires_human_approval: bool = True


class GraphFeatures(BaseModel):
    in_degree: int
    out_degree: int
    total_inflow: float
    total_outflow: float
    inflow_outflow_ratio: float | None
    median_pass_through_hours: float | None
    repeated_amount_count: int
    detected_patterns: list[str]
    evidence_transaction_ids: list[str]


class ToolCall(BaseModel):
    tool: str
    status: Literal["completed", "failed"] = "completed"
    detail: str
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class InvestigationResult(BaseModel):
    alert: dict[str, Any]
    customer: dict[str, Any]
    account: dict[str, Any]
    transactions: list[dict[str, Any]]
    related_accounts: list[dict[str, Any]]
    previous_cases: list[dict[str, Any]]
    graph_features: GraphFeatures
    agent_output: AgentOutput
    follow_up_tasks: list[dict[str, Any]]
    tool_calls: list[ToolCall]
    model_provider: str
    approval_state: Literal["PENDING_APPROVAL"] = "PENDING_APPROVAL"


class AlertContext(BaseModel):
    alert: dict[str, Any]
    customer: dict[str, Any]
    account: dict[str, Any]
    transactions: list[dict[str, Any]]
    related_accounts: list[dict[str, Any]]
    case: dict[str, Any]


class DecisionRequest(BaseModel):
    action: Literal["save", "edit", "reject"]
    memo: str | None = None
    tasks: list[dict[str, Any]] | None = None


class DecisionResult(BaseModel):
    case_id: str
    action: str
    status: str
    write_tool_calls: list[ToolCall]

