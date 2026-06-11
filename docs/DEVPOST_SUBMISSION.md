# Devpost Submission Draft

## Project Name

FraudOps Agent

## Tagline

An AI-powered alert review agent that investigates synthetic financial alerts,
generates evidence-backed analyst memos, and updates cases through MongoDB MCP
under human approval.

## Track

MongoDB

## Inspiration

Financial institutions generate large alert queues that require analysts to
collect account context, inspect transactions, understand network behavior,
document findings, and update case systems. Much of this work is repetitive,
but high-impact decisions must remain with a human analyst.

## What It Does

FraudOps Agent completes a multi-step alert review workflow:

1. Retrieves alert, customer, account, transaction, related-account, and case
   context through MongoDB MCP.
2. Computes deterministic network features in Python with NetworkX.
3. Uses Gemini to generate a schema-validated analyst memo grounded in supplied
   transaction evidence.
4. Displays transaction graphs, RuleDNA lineage, findings, limitations, and
   follow-up tasks.
5. Waits for explicit human approval.
6. Saves the memo and tasks and changes the case from `OPEN` to `REVIEWED`
   through MongoDB MCP.

The system never makes a final fraud determination or recommends a SAR.

## How We Built It

- Gemini 3.5 Flash through Vertex AI for structured memo generation
- Google Agent Development Kit Runner for the live memo workflow and MCP toolset
- FastAPI for the approval-gated workflow API
- Next.js for the analyst workspace
- MongoDB Atlas and the official MongoDB MCP Server
- NetworkX for deterministic graph features
- Cloud Run for hosted services
- Pytest for workflow and safety evaluation

## Challenges

The main design challenge was separating probabilistic reasoning from
deterministic evidence. Gemini does not calculate network metrics. The backend
calculates all graph features, validates transaction references, and supplies
those facts to the model. A second challenge was preserving human control:
MongoDB writes are structurally separated from investigation and run only after
the analyst selects Save.

## Accomplishments

- Full workflow rather than a chat-only interface
- Evidence-backed structured outputs
- Human approval before every case write-back
- Deterministic graph analysis
- Visible MongoDB MCP tool activity
- Synthetic dataset with 1,000 transactions and 25 alerts
- Eight automated evaluations covering evidence, safety, tools, and write-back
- Public demo architecture that keeps Gemini and MongoDB credentials server-side

## What We Learned

Reliable agent workflows require explicit ownership boundaries. Deterministic
code should calculate measurable facts, the model should explain those facts,
and a human should approve consequential actions. MCP provides a clean boundary
between the agent workflow and operational data systems.

## What's Next

- Durable workflow state across multiple Cloud Run instances
- Analyst authentication and role-based access control
- Audit logs and observability
- Additional synthetic alert scenarios
- Policy-version comparison in RuleDNA

## Demo Video Script

0:00-0:20 — Introduce the alert-review problem and safety boundary.

0:20-0:40 — Open the queue and select high-risk alert A-1027.

0:40-1:15 — Show customer/account context, transactions, graph, and RuleDNA.

1:15-1:45 — Run the agent and show MongoDB MCP retrieval tool calls.

1:45-2:20 — Show deterministic pass-through/fan-out features and Gemini memo.

2:20-2:45 — Explain required safety language and human approval.

2:45-3:00 — Save and show memo/tasks written and `OPEN -> REVIEWED`.

Closing line:

> FraudOps Agent transforms alert review from a manual investigation process
> into an AI-assisted workflow with human oversight.
