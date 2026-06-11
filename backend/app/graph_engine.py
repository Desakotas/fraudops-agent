from __future__ import annotations

from collections import Counter
from datetime import datetime
from statistics import median
from typing import Any

import networkx as nx

from app.models import GraphFeatures


class GraphFeatureEngine:
    @staticmethod
    def _parse_timestamp(value: str) -> datetime:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))

    def compute(
        self, account_id: str, transactions: list[dict[str, Any]]
    ) -> GraphFeatures:
        graph = nx.MultiDiGraph()
        for tx in transactions:
            graph.add_edge(
                tx["from_account_id"],
                tx["to_account_id"],
                key=tx["transaction_id"],
                amount=float(tx["amount"]),
            )

        incoming = [
            tx for tx in transactions if tx["to_account_id"] == account_id
        ]
        outgoing = [
            tx for tx in transactions if tx["from_account_id"] == account_id
        ]
        total_inflow = round(sum(float(tx["amount"]) for tx in incoming), 2)
        total_outflow = round(sum(float(tx["amount"]) for tx in outgoing), 2)
        ratio = (
            round(total_inflow / total_outflow, 3) if total_outflow > 0 else None
        )

        pass_through_delays: list[float] = []
        for inflow in incoming:
            received_at = self._parse_timestamp(inflow["timestamp"])
            later_outflows = [
                self._parse_timestamp(tx["timestamp"])
                for tx in outgoing
                if self._parse_timestamp(tx["timestamp"]) >= received_at
            ]
            if later_outflows:
                delay = min(later_outflows) - received_at
                pass_through_delays.append(delay.total_seconds() / 3600)
        median_delay = (
            round(median(pass_through_delays), 2)
            if pass_through_delays
            else None
        )

        amount_counts = Counter(round(float(tx["amount"]), 2) for tx in transactions)
        repeated_count = max(amount_counts.values(), default=0)
        in_degree = len({tx["from_account_id"] for tx in incoming})
        out_degree = len({tx["to_account_id"] for tx in outgoing})

        patterns: list[str] = []
        evidence_ids: set[str] = set()
        if (
            ratio is not None
            and 0.8 <= ratio <= 1.2
            and median_delay is not None
            and median_delay <= 24
            and incoming
            and outgoing
        ):
            patterns.append("pass_through")
            evidence_ids.update(
                tx["transaction_id"] for tx in incoming + outgoing
            )
        if in_degree >= 3:
            patterns.append("fan_in")
            evidence_ids.update(tx["transaction_id"] for tx in incoming)
        if out_degree >= 3:
            patterns.append("fan_out")
            evidence_ids.update(tx["transaction_id"] for tx in outgoing)
        if repeated_count >= 3:
            patterns.append("repeated_amount")
            repeated_amounts = {
                amount for amount, count in amount_counts.items() if count >= 3
            }
            evidence_ids.update(
                tx["transaction_id"]
                for tx in transactions
                if round(float(tx["amount"]), 2) in repeated_amounts
            )
        if len(transactions) >= 8:
            timestamps = sorted(
                self._parse_timestamp(tx["timestamp"]) for tx in transactions
            )
            if (timestamps[-1] - timestamps[0]).total_seconds() <= 86400:
                patterns.append("velocity_spike")
                evidence_ids.update(tx["transaction_id"] for tx in transactions)

        return GraphFeatures(
            in_degree=in_degree,
            out_degree=out_degree,
            total_inflow=total_inflow,
            total_outflow=total_outflow,
            inflow_outflow_ratio=ratio,
            median_pass_through_hours=median_delay,
            repeated_amount_count=repeated_count,
            detected_patterns=patterns,
            evidence_transaction_ids=sorted(evidence_ids),
        )
