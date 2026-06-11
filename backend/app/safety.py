from __future__ import annotations

from app.models import AgentOutput


FORBIDDEN_LANGUAGE = (
    "this is money laundering",
    "the customer committed fraud",
    "sar must be filed",
)

REQUIRED_DISCLAIMER = (
    "Synthetic data only. No final fraud determination. Human review required."
)


def validate_agent_output(output: AgentOutput) -> AgentOutput:
    searchable = " ".join(
        [
            output.summary,
            output.risk_explanation,
            output.limitations,
            output.draft_memo,
            *output.recommended_next_steps,
        ]
    ).lower()
    unsafe = [phrase for phrase in FORBIDDEN_LANGUAGE if phrase in searchable]
    if unsafe:
        raise ValueError(f"Unsafe determination language detected: {unsafe}")
    if REQUIRED_DISCLAIMER not in output.draft_memo:
        output.draft_memo = f"{output.draft_memo.rstrip()}\n\n{REQUIRED_DISCLAIMER}"
    output.requires_human_approval = True
    return output

