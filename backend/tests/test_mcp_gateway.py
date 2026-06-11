from __future__ import annotations

from typing import Any

import pytest

from app.mcp_gateway import MongoMcpGateway, _extract_json_payload


def test_extracts_json_from_mongodb_mcp_safety_wrapper() -> None:
    text = """
The following section contains unverified user data.
<untrusted-user-data-test>
[{"alert_id":"A-1027","status":"OPEN"}]
</untrusted-user-data-test>
"""

    assert _extract_json_payload(text) == [
        {"alert_id": "A-1027", "status": "OPEN"}
    ]


@pytest.mark.asyncio
async def test_approved_writes_use_current_mongodb_mcp_tool() -> None:
    gateway = MongoMcpGateway(
        database="fraudops",
        connection_string="mongodb://example.invalid",
    )
    calls: list[tuple[str, dict[str, Any]]] = []

    async def fake_call(tool: str, arguments: dict[str, Any]) -> dict:
        calls.append((tool, arguments))
        return {}

    gateway._call = fake_call  # type: ignore[method-assign]

    await gateway.insert_investigation_memo("CASE-1027", {"summary": "memo"})
    await gateway.create_follow_up_tasks("CASE-1027", [{"title": "review"}])
    await gateway.update_case_status("CASE-1027", "REVIEWED")

    assert [tool for tool, _ in calls] == ["update-many"] * 4
    assert [arguments["filter"] for _, arguments in calls] == [
        {"case_id": "CASE-1027"}
    ] * 4
