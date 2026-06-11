from __future__ import annotations

import uuid

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.models import AgentOutput


async def generate_structured_memo_with_adk(
    *,
    model: str,
    instruction: str,
    evidence_json: str,
) -> AgentOutput:
    """Run the production memo reasoning step through Google ADK."""

    agent = LlmAgent(
        name="fraudops_memo_agent",
        description="Produces an evidence-backed synthetic alert review memo.",
        model=model,
        instruction=instruction,
        output_schema=AgentOutput,
        mode="single_turn",
    )
    session_service = InMemorySessionService()
    session_id = uuid.uuid4().hex
    app_name = "fraudops"
    user_id = "human_analyst"
    await session_service.create_session(
        app_name=app_name,
        user_id=user_id,
        session_id=session_id,
    )
    runner = Runner(
        app_name=app_name,
        agent=agent,
        session_service=session_service,
    )
    message = types.Content(
        role="user",
        parts=[
            types.Part(
                text=(
                    "Create the structured analyst output from this evidence. "
                    "Do not retrieve or invent additional facts.\n\n"
                    f"{evidence_json}"
                )
            )
        ],
    )

    final_text = ""
    async for event in runner.run_async(
        user_id=user_id,
        session_id=session_id,
        new_message=message,
    ):
        if event.is_final_response() and event.content and event.content.parts:
            final_text = "".join(
                part.text or "" for part in event.content.parts
            )
    if not final_text:
        raise RuntimeError("Google ADK returned no final memo")
    return AgentOutput.model_validate_json(final_text)

