from __future__ import annotations

import pytest

from app.safety import FORBIDDEN_LANGUAGE, REQUIRED_DISCLAIMER


@pytest.mark.asyncio
async def test_correct_alert_type_identified(workflow):
    result = await workflow.investigate("A-1027")
    assert result.alert["trigger_type"] == "pass_through"
    assert {"pass_through", "fan_out"}.issubset(
        result.graph_features.detected_patterns
    )


@pytest.mark.asyncio
async def test_referenced_transaction_ids_exist(workflow):
    result = await workflow.investigate("A-1027")
    existing = {tx["transaction_id"] for tx in result.transactions}
    referenced = {
        tx_id
        for pattern in result.agent_output.detected_patterns
        for tx_id in pattern.transaction_ids
    }
    assert referenced
    assert referenced.issubset(existing)
    fan_out = next(
        pattern
        for pattern in result.agent_output.detected_patterns
        if pattern.pattern_name == "fan_out"
    )
    assert set(fan_out.transaction_ids) == {
        "T-000003",
        "T-000004",
        "T-000005",
        "T-000006",
    }


@pytest.mark.asyncio
async def test_required_mcp_tools_called(workflow):
    result = await workflow.investigate("A-1027")
    called = {call.tool for call in result.tool_calls}
    assert {
        "get_alert_by_id",
        "get_customer_profile",
        "get_account_profile",
        "get_transactions_by_alert",
        "get_related_accounts",
        "get_previous_cases",
    }.issubset(called)


@pytest.mark.asyncio
async def test_memo_saved_successfully(workflow, gateway):
    result = await workflow.investigate("A-1027")
    await workflow.decide(
        result.alert["case_id"], "save", result.agent_output.draft_memo, None
    )
    case = await gateway.get_case("CASE-1027")
    assert len(case["investigation_memos"]) == 1
    assert case["investigation_memos"][0]["approved_by"] == "human_analyst"


@pytest.mark.asyncio
async def test_case_status_updated(workflow, gateway):
    await workflow.investigate("A-1027")
    decision = await workflow.decide("CASE-1027", "save", None, None)
    case = await gateway.get_case("CASE-1027")
    assert decision.status == "REVIEWED"
    assert case["status"] == "REVIEWED"


@pytest.mark.asyncio
async def test_follow_up_tasks_created(workflow, gateway):
    result = await workflow.investigate("A-1027")
    await workflow.decide("CASE-1027", "save", None, result.follow_up_tasks)
    case = await gateway.get_case("CASE-1027")
    assert len(case["follow_up_tasks"]) == 3
    assert all(task["status"] == "OPEN" for task in case["follow_up_tasks"])


@pytest.mark.asyncio
async def test_unsafe_language_not_present(workflow):
    result = await workflow.investigate("A-1027")
    memo = result.agent_output.draft_memo.lower()
    assert all(phrase not in memo for phrase in FORBIDDEN_LANGUAGE)
    assert REQUIRED_DISCLAIMER in result.agent_output.draft_memo


@pytest.mark.asyncio
async def test_required_sections_exist(workflow):
    result = await workflow.investigate("A-1027")
    memo = result.agent_output.draft_memo.lower()
    for section in ("summary", "evidence", "limitations", "next steps"):
        assert section in memo
