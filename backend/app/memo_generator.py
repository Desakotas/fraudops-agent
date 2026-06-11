from __future__ import annotations

import json
import logging
import os
from collections import Counter
from typing import Any

from app.adk_memo import generate_structured_memo_with_adk
from app.models import AgentOutput, GraphFeatures, PatternEvidence
from app.safety import REQUIRED_DISCLAIMER, validate_agent_output

logger = logging.getLogger(__name__)


SYSTEM_POLICY = """
You are FraudOps Agent, an assistant for human financial-alert analysts.
Use only the supplied synthetic evidence. Never make a final fraud or money
laundering determination and never recommend filing a SAR. Use calibrated
language such as "may warrant review", "potentially consistent with", and
"requires additional context". Cite only transaction IDs in the supplied
evidence. The memo must include Summary, Evidence, Limitations, and Next Steps,
then end with the exact disclaimer:
Synthetic data only. No final fraud determination. Human review required.
""".strip()


class MemoGenerator:
    def __init__(
        self,
        backend: str,
        api_key: str | None,
        model: str,
        project: str | None,
        location: str,
    ):
        self.backend = backend
        self.api_key = api_key
        self.model = model
        self.project = project
        self.location = location

    async def generate(
        self,
        alert: dict[str, Any],
        customer: dict[str, Any],
        account: dict[str, Any],
        transactions: list[dict[str, Any]],
        graph_features: GraphFeatures,
        previous_cases: list[dict[str, Any]],
    ) -> tuple[AgentOutput, str]:
        configured = (
            self.backend == "vertex" and bool(self.project)
        ) or (
            self.backend == "developer" and bool(self.api_key)
        )
        if configured:
            try:
                output = await self._generate_with_gemini(
                    alert,
                    customer,
                    account,
                    transactions,
                    graph_features,
                    previous_cases,
                )
                return (
                    validate_agent_output(output),
                    f"adk:{self.backend}:gemini:{self.model}",
                )
            except Exception:
                # The deterministic draft keeps the demo usable if the API is
                # unavailable; production telemetry should alert on this path.
                logger.exception(
                    "Gemini memo generation failed; using deterministic fallback"
                )
        return (
            validate_agent_output(
                self._generate_deterministic(
                    alert, account, transactions, graph_features
                )
            ),
            "deterministic-demo-fallback",
        )

    async def _generate_with_gemini(
        self,
        alert: dict[str, Any],
        customer: dict[str, Any],
        account: dict[str, Any],
        transactions: list[dict[str, Any]],
        graph_features: GraphFeatures,
        previous_cases: list[dict[str, Any]],
    ) -> AgentOutput:
        if self.backend == "vertex":
            os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "true"
            os.environ["GOOGLE_CLOUD_PROJECT"] = self.project or ""
            os.environ["GOOGLE_CLOUD_LOCATION"] = self.location
        else:
            os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "false"
            os.environ["GOOGLE_API_KEY"] = self.api_key or ""
        evidence = {
            "alert": alert,
            "customer": customer,
            "account": account,
            "transactions": transactions,
            "graph_features": graph_features.model_dump(),
            "previous_cases": previous_cases,
        }
        return await generate_structured_memo_with_adk(
            model=self.model,
            instruction=SYSTEM_POLICY,
            evidence_json=json.dumps(evidence),
        )

    def _generate_deterministic(
        self,
        alert: dict[str, Any],
        account: dict[str, Any],
        transactions: list[dict[str, Any]],
        features: GraphFeatures,
    ) -> AgentOutput:
        patterns: list[PatternEvidence] = []
        amount_counts = Counter(float(tx["amount"]) for tx in transactions)
        for pattern in features.detected_patterns:
            if pattern == "pass_through":
                tx_ids = [
                    tx["transaction_id"]
                    for tx in transactions
                    if tx["to_account_id"] == account["account_id"]
                    or tx["from_account_id"] == account["account_id"]
                ]
                evidence = (
                    f"${features.total_inflow:,.2f} entered and "
                    f"${features.total_outflow:,.2f} exited the account; "
                    f"median observed delay was "
                    f"{features.median_pass_through_hours} hours."
                )
            elif pattern == "fan_out":
                tx_ids = [
                    tx["transaction_id"]
                    for tx in transactions
                    if tx["from_account_id"] == account["account_id"]
                ]
                evidence = (
                    f"Outgoing transfers reached {features.out_degree} "
                    "distinct counterparties."
                )
            elif pattern == "fan_in":
                tx_ids = [
                    tx["transaction_id"]
                    for tx in transactions
                    if tx["to_account_id"] == account["account_id"]
                ]
                evidence = (
                    f"Incoming transfers originated from {features.in_degree} "
                    "distinct counterparties."
                )
            elif pattern == "repeated_amount":
                repeated_amounts = {
                    amount for amount, count in amount_counts.items() if count >= 3
                }
                tx_ids = [
                    tx["transaction_id"]
                    for tx in transactions
                    if float(tx["amount"]) in repeated_amounts
                ]
                evidence = (
                    f"One transfer amount appeared "
                    f"{features.repeated_amount_count} times."
                )
            else:
                tx_ids = [tx["transaction_id"] for tx in transactions]
                evidence = (
                    f"{len(transactions)} linked transfers occurred within "
                    "the review window."
                )
            patterns.append(
                PatternEvidence(
                    pattern_name=pattern,
                    evidence=evidence,
                    transaction_ids=tx_ids,
                )
            )

        pattern_text = ", ".join(
            pattern.replace("_", " ") for pattern in features.detected_patterns
        )
        summary = (
            f"Alert {alert['alert_id']} identified activity potentially "
            f"consistent with {pattern_text or 'the configured rule criteria'} "
            f"on account {account['account_id']}."
        )
        evidence_lines = "\n".join(
            f"- {pattern.pattern_name.replace('_', ' ').title()}: "
            f"{pattern.evidence} Transactions: "
            f"{', '.join(pattern.transaction_ids)}"
            for pattern in patterns
        )
        next_steps = [
            "Confirm the business purpose for the linked transfers.",
            "Review counterparty relationships and expected account activity.",
            "Compare the activity with prior case history and available KYC context.",
        ]
        memo = f"""Summary
{summary}

Evidence
{evidence_lines or "- No deterministic network pattern met the configured threshold."}

Limitations
The review uses a synthetic, alert-scoped transaction window and does not include external ownership, device, or source-of-funds context. The activity requires additional context and should be reviewed by a human analyst.

Next Steps
{chr(10).join(f"- {step}" for step in next_steps)}

{REQUIRED_DISCLAIMER}"""
        return AgentOutput(
            alert_id=alert["alert_id"],
            case_id=alert["case_id"],
            summary=summary,
            detected_patterns=patterns,
            risk_explanation=(
                f"The rule score of {alert['risk_score']} is supported by "
                f"deterministic network features including an inflow/outflow "
                f"ratio of {features.inflow_outflow_ratio} and "
                f"{features.out_degree} outgoing counterparties. These signals "
                "may warrant review but are not a final determination."
            ),
            limitations=(
                "Synthetic alert-scoped data omits external ownership, device, "
                "and source-of-funds context."
            ),
            recommended_next_steps=next_steps,
            draft_memo=memo,
            requires_human_approval=True,
        )
