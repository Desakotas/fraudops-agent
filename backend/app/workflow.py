from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from fastapi import HTTPException

from app.graph_engine import GraphFeatureEngine
from app.memo_generator import MemoGenerator
from app.models import (
    AlertContext,
    DecisionResult,
    GraphFeatures,
    InvestigationResult,
    ToolCall,
)
from app.repository import DataGateway


class FraudOpsWorkflow:
    def __init__(
        self,
        gateway: DataGateway,
        graph_engine: GraphFeatureEngine,
        memo_generator: MemoGenerator,
    ):
        self.gateway = gateway
        self.graph_engine = graph_engine
        self.memo_generator = memo_generator
        self._drafts: dict[str, InvestigationResult] = {}
        self._approval_lock = asyncio.Lock()

    async def _tool(
        self,
        calls: list[ToolCall],
        name: str,
        detail: str,
        operation: Callable[[], Awaitable[Any]],
    ) -> Any:
        try:
            result = await operation()
            calls.append(ToolCall(tool=name, detail=detail))
            return result
        except Exception:
            calls.append(ToolCall(tool=name, detail=detail, status="failed"))
            raise

    async def get_context(self, alert_id: str) -> AlertContext:
        alert = await self.gateway.get_alert_by_id(alert_id)
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")
        customer, account, transactions, related, case = await asyncio.gather(
            self.gateway.get_customer_profile(alert["customer_id"]),
            self.gateway.get_account_profile(alert["account_id"]),
            self.gateway.get_transactions_by_alert(alert_id),
            self.gateway.get_related_accounts(alert["account_id"]),
            self.gateway.get_case(alert["case_id"]),
        )
        if not customer or not account or not case:
            raise HTTPException(
                status_code=500, detail="Alert references incomplete seed data"
            )
        return AlertContext(
            alert=alert,
            customer=customer,
            account=account,
            transactions=transactions,
            related_accounts=related,
            case=case,
        )

    async def investigate(self, alert_id: str) -> InvestigationResult:
        calls: list[ToolCall] = []
        alert = await self._tool(
            calls,
            "get_alert_by_id",
            f"Retrieved {alert_id}",
            lambda: self.gateway.get_alert_by_id(alert_id),
        )
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")

        customer = await self._tool(
            calls,
            "get_customer_profile",
            f"Retrieved {alert['customer_id']}",
            lambda: self.gateway.get_customer_profile(alert["customer_id"]),
        )
        account = await self._tool(
            calls,
            "get_account_profile",
            f"Retrieved {alert['account_id']}",
            lambda: self.gateway.get_account_profile(alert["account_id"]),
        )
        transactions = await self._tool(
            calls,
            "get_transactions_by_alert",
            f"Retrieved transactions linked to {alert_id}",
            lambda: self.gateway.get_transactions_by_alert(alert_id),
        )
        related_accounts = await self._tool(
            calls,
            "get_related_accounts",
            f"Resolved counterparties for {alert['account_id']}",
            lambda: self.gateway.get_related_accounts(alert["account_id"]),
        )
        previous_cases = await self._tool(
            calls,
            "get_previous_cases",
            f"Retrieved case history for {alert['customer_id']}",
            lambda: self.gateway.get_previous_cases(alert["customer_id"]),
        )
        if not customer or not account:
            raise HTTPException(
                status_code=500, detail="Alert references missing customer/account"
            )

        graph_features = self.graph_engine.compute(
            account["account_id"], transactions
        )
        calls.append(
            ToolCall(
                tool="compute_graph_features",
                detail=(
                    f"Computed {len(graph_features.detected_patterns)} "
                    "deterministic patterns"
                ),
            )
        )
        agent_output, provider = await self.memo_generator.generate(
            alert,
            customer,
            account,
            transactions,
            graph_features,
            previous_cases,
        )
        calls.append(
            ToolCall(
                tool="google_adk_generate_structured_memo",
                detail=f"Google ADK generated approval-gated memo with {provider}",
            )
        )
        tasks = [
            {
                "task_id": f"{alert['case_id']}-T{index}",
                "title": title,
                "status": "OPEN",
            }
            for index, title in enumerate(
                agent_output.recommended_next_steps, start=1
            )
        ]
        result = InvestigationResult(
            alert=alert,
            customer=customer,
            account=account,
            transactions=transactions,
            related_accounts=related_accounts,
            previous_cases=previous_cases,
            graph_features=graph_features,
            agent_output=agent_output,
            follow_up_tasks=tasks,
            tool_calls=calls,
            model_provider=provider,
        )
        self._drafts[alert["case_id"]] = result
        return result

    def get_draft(self, case_id: str) -> InvestigationResult:
        draft = self._drafts.get(case_id)
        if not draft:
            raise HTTPException(
                status_code=404,
                detail="No pending memo. Run the investigation first.",
            )
        return draft

    async def decide(
        self,
        case_id: str,
        action: str,
        memo: str | None,
        tasks: list[dict[str, Any]] | None,
    ) -> DecisionResult:
        draft = self.get_draft(case_id)
        if action == "edit":
            if not memo:
                raise HTTPException(
                    status_code=422, detail="Edited memo cannot be empty"
                )
            draft.agent_output.draft_memo = memo
            if tasks is not None:
                draft.follow_up_tasks = tasks
            return DecisionResult(
                case_id=case_id,
                action=action,
                status="PENDING_APPROVAL",
                write_tool_calls=[],
            )
        if action == "reject":
            self._drafts.pop(case_id, None)
            return DecisionResult(
                case_id=case_id,
                action=action,
                status="REJECTED",
                write_tool_calls=[],
            )

        calls: list[ToolCall] = []
        async with self._approval_lock:
            approved_memo = memo or draft.agent_output.draft_memo
            approved_tasks = tasks or draft.follow_up_tasks
            memo_document = {
                **draft.agent_output.model_dump(),
                "draft_memo": approved_memo,
                "approved_at": datetime.now(timezone.utc).isoformat(),
                "approved_by": "human_analyst",
            }
            await self._tool(
                calls,
                "insert_investigation_memo",
                f"Saved approved memo for {case_id}",
                lambda: self.gateway.insert_investigation_memo(
                    case_id, memo_document
                ),
            )
            await self._tool(
                calls,
                "create_follow_up_tasks",
                f"Created {len(approved_tasks)} follow-up tasks",
                lambda: self.gateway.create_follow_up_tasks(
                    case_id, approved_tasks
                ),
            )
            await self._tool(
                calls,
                "update_case_status",
                f"Changed {case_id} from OPEN to REVIEWED",
                lambda: self.gateway.update_case_status(case_id, "REVIEWED"),
            )
            self._drafts.pop(case_id, None)
        return DecisionResult(
            case_id=case_id,
            action=action,
            status="REVIEWED",
            write_tool_calls=calls,
        )
