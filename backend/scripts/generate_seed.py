from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

SEED = 382
OUTPUT = Path(__file__).resolve().parents[1] / "data" / "seed.json"
ALERT_TYPES = [
    "velocity_spike",
    "fan_in",
    "fan_out",
    "pass_through",
    "repeated_amount",
]


def iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def build_seed() -> dict:
    rng = random.Random(SEED)
    customers = []
    for index in range(1, 51):
        customers.append(
            {
                "customer_id": f"CUST-{index:03d}",
                "name": "Avery Stone" if index == 27 else f"Synthetic Customer {index:02d}",
                "customer_type": "individual" if index % 5 else "business",
                "kyc_risk": ["LOW", "MEDIUM", "HIGH"][index % 3],
                "occupation": [
                    "consulting",
                    "retail",
                    "technology",
                    "property management",
                ][index % 4],
                "country": "US",
                "onboarded_at": f"202{index % 5}-0{(index % 8) + 1}-15T14:00:00Z",
            }
        )

    accounts = []
    for index in range(1, 101):
        customer_index = ((index - 1) // 2) + 1
        accounts.append(
            {
                "account_id": f"ACCT-{index:04d}",
                "customer_id": f"CUST-{customer_index:03d}",
                "account_type": "checking" if index % 3 else "business_checking",
                "status": "ACTIVE",
                "opened_at": f"202{index % 5}-03-12T13:00:00Z",
                "balance": round(5000 + rng.random() * 85000, 2),
                "expected_monthly_volume": round(8000 + rng.random() * 50000, 2),
            }
        )

    base = datetime(2026, 5, 12, 9, tzinfo=timezone.utc)
    crafted = [
        ("ACCT-0031", "ACCT-0053", 9800.00, 0),
        ("ACCT-0042", "ACCT-0053", 7600.00, 0.5),
        ("ACCT-0053", "ACCT-0071", 4400.00, 3.25),
        ("ACCT-0053", "ACCT-0072", 4200.00, 4),
        ("ACCT-0053", "ACCT-0073", 4500.00, 5.17),
        ("ACCT-0053", "ACCT-0074", 4000.00, 6.33),
    ]
    transactions = []
    for index, (source, target, amount, hours) in enumerate(crafted, start=1):
        transactions.append(
            {
                "transaction_id": f"T-{index:06d}",
                "from_account_id": source,
                "to_account_id": target,
                "amount": amount,
                "currency": "USD",
                "timestamp": iso(base + timedelta(hours=hours)),
                "channel": "ACH",
                "alert_ids": ["A-1027"],
            }
        )

    for index in range(7, 1001):
        source_index = rng.randint(1, 100)
        target_index = rng.randint(1, 99)
        if target_index >= source_index:
            target_index += 1
        occurred_at = base - timedelta(days=rng.randint(1, 120)) + timedelta(
            minutes=rng.randint(0, 1439)
        )
        transactions.append(
            {
                "transaction_id": f"T-{index:06d}",
                "from_account_id": f"ACCT-{source_index:04d}",
                "to_account_id": f"ACCT-{target_index:04d}",
                "amount": round(rng.uniform(75, 14950), 2),
                "currency": "USD",
                "timestamp": iso(occurred_at),
                "channel": rng.choice(["ACH", "WIRE", "INTERNAL"]),
                "alert_ids": [],
            }
        )

    alert_ids = [f"A-{1001 + index}" for index in range(24)] + ["A-1027"]
    alerts = []
    for index, alert_id in enumerate(alert_ids):
        if alert_id == "A-1027":
            alert = {
                "alert_id": alert_id,
                "case_id": "CASE-1027",
                "customer_id": "CUST-027",
                "account_id": "ACCT-0053",
                "trigger_type": "pass_through",
                "risk_score": 92,
                "status": "OPEN",
                "created_at": "2026-05-12T16:10:00Z",
                "rule": {
                    "rule_id": "AML-382",
                    "name": "Structuring Detection",
                    "description": "Rapid movement of received funds to multiple counterparties.",
                },
                "rule_lineage": [
                    {"kind": "guidance", "label": "OCC Guidance 2024-15"},
                    {"kind": "policy", "label": "AML Policy v2.3"},
                    {"kind": "change", "label": "JIRA AML-421"},
                    {"kind": "rule", "label": "AML-382"},
                    {"kind": "alert", "label": "Alert A-1027"},
                ],
                "expected_patterns": ["pass_through", "fan_out"],
                "transaction_ids": [f"T-{item:06d}" for item in range(1, 7)],
            }
        else:
            account_index = (index * 3 % 100) + 1
            customer_index = ((account_index - 1) // 2) + 1
            tx_indexes = rng.sample(range(7, 1001), 6)
            for tx_index in tx_indexes:
                transactions[tx_index - 1]["alert_ids"].append(alert_id)
            trigger = ALERT_TYPES[index % len(ALERT_TYPES)]
            alert = {
                "alert_id": alert_id,
                "case_id": f"CASE-{alert_id.split('-')[1]}",
                "customer_id": f"CUST-{customer_index:03d}",
                "account_id": f"ACCT-{account_index:04d}",
                "trigger_type": trigger,
                "risk_score": 41 + ((index * 7) % 48),
                "status": "OPEN" if index % 4 else "IN_REVIEW",
                "created_at": iso(base - timedelta(hours=index * 7 + 5)),
                "rule": {
                    "rule_id": f"AML-{210 + index}",
                    "name": trigger.replace("_", " ").title(),
                    "description": "Synthetic threshold-based monitoring rule.",
                },
                "rule_lineage": [
                    {"kind": "guidance", "label": "Synthetic Guidance 2025-04"},
                    {"kind": "policy", "label": "AML Policy v2.3"},
                    {"kind": "change", "label": f"JIRA AML-{300 + index}"},
                    {"kind": "rule", "label": f"AML-{210 + index}"},
                    {"kind": "alert", "label": f"Alert {alert_id}"},
                ],
                "expected_patterns": [trigger],
                "transaction_ids": [
                    f"T-{tx_index:06d}" for tx_index in sorted(tx_indexes)
                ],
            }
        alerts.append(alert)

    case_alerts = ["A-1027", "A-1001", "A-1002", "A-1003", "A-1004"]
    cases = []
    alert_by_id = {alert["alert_id"]: alert for alert in alerts}
    for alert_id in case_alerts:
        alert = alert_by_id[alert_id]
        cases.append(
            {
                "case_id": alert["case_id"],
                "alert_id": alert_id,
                "customer_id": alert["customer_id"],
                "status": "OPEN",
                "created_at": alert["created_at"],
                "investigation_memos": [],
                "follow_up_tasks": [],
            }
        )

    return {
        "metadata": {
            "synthetic": True,
            "seed": SEED,
            "generated_at": "2026-06-11T12:00:00Z",
        },
        "customers": customers,
        "accounts": accounts,
        "transactions": transactions,
        "alerts": alerts,
        "cases": cases,
    }


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8") as handle:
        json.dump(build_seed(), handle, indent=2)
        handle.write("\n")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()

