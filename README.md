# FraudOps Agent

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)

**Google Cloud Rapid Agent Hackathon · MongoDB Partner Track**

FraudOps Agent is an approval-gated alert investigation workflow for the Google
Cloud Rapid Agent Hackathon. It retrieves synthetic evidence, computes
deterministic graph features, asks Gemini for a structured analyst memo, and
writes approved results to MongoDB through MCP.

## Architecture

- `frontend/`: Next.js analyst queue, review workspace, graph, RuleDNA, and memo approval
- `backend/`: FastAPI workflow, Google ADK agent, Gemini structured output, graph engine
- `backend/data/seed.json`: 50 customers, 100 accounts, 1,000 transactions, 25 alerts, 5 cases
- `backend/fraudops_adk/`: deployable ADK `root_agent` with a filtered MongoDB MCP toolset
- `backend/tests/`: the eight PRD evaluation checks
- `docs/SUBMISSION_CHECKLIST.md`: final Devpost and demo checklist
- `docs/DEPLOYMENT_SECURITY.md`: public demo security boundary

The FastAPI workflow owns the safety boundary. Retrieval tools are read-only.
`insert_investigation_memo`, `create_follow_up_tasks`, and
`update_case_status` are called only after a human submits `Save`.

## Local demo

Prerequisites: Python 3.11+, Node.js 20.19+, and npm.

```bash
cp .env.example .env
python3 backend/scripts/generate_seed.py
python3 -m venv .venv
source .venv/bin/activate
pip install -e "./backend[dev]"
cd frontend && npm install && cd ..
```

Run the API and frontend in separate terminals:

```bash
make api
make web
```

Open `http://localhost:3000`, select `A-1027`, run the agent, review the memo,
and save it. Without Vertex credentials, local mode uses an explicitly labeled
deterministic memo fallback.

## Connect Gemini through Vertex AI

Vertex AI is the recommended and default backend because the hackathon requires
Google Cloud AI tooling and Google Cloud trial credit does not cover Gemini API
costs billed through Google AI Studio.

```dotenv
DATA_MODE=synthetic
GENAI_BACKEND=vertex
GEMINI_MODEL=gemini-3.5-flash
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=global
GOOGLE_GENAI_USE_VERTEXAI=true
```

Enable the API and create local Application Default Credentials:

```bash
gcloud services enable aiplatform.googleapis.com
gcloud auth application-default login
```

Restart the API, review `A-1027`, and confirm the UI model label changes from
`deterministic-demo-fallback` to
`adk:vertex:gemini:gemini-3.5-flash`.

The optional `GENAI_BACKEND=developer` and `GOOGLE_API_KEY` configuration is
retained for local experimentation only and is not recommended for the final
submission.

## MongoDB MCP mode

Generate and load the synthetic collections into Atlas:

```bash
cp .env.example .env
# Edit .env and set MDB_MCP_CONNECTION_STRING before continuing.
.venv/bin/python backend/scripts/load_mongodb.py
```

For local development, use the official MongoDB MCP Server over stdio:

```dotenv
DATA_MODE=mcp
MONGODB_DATABASE=fraudops
MDB_MCP_CONNECTION_STRING=mongodb+srv://...
MDB_MCP_SERVER_URL=
MCP_AUTH_TOKEN=
```

The API starts `mongodb-mcp-server@latest` through `npx`. Because the approved
workflow writes the memo and status, the MCP server runs with write access. Use
a dedicated Atlas database user scoped to the `fraudops` database.

For Cloud Run, use an authenticated remote MongoDB MCP Server:

```bash
export DATA_MODE=mcp
export MDB_MCP_SERVER_URL='https://your-mcp-service.example/mcp'
export MCP_AUTH_TOKEN='...'
```

The adapter translates the FraudOps domain tools to the official `find` and
`update-many` MCP tools. Filters use unique case and alert IDs so each approved
write targets one logical record.

After configuring both integrations, run:

```bash
make check-integrations
```

Expected output contains both `[Gemini/vertex] OK` and `[MongoDB MCP] OK`.

To inspect the agent directly with ADK:

```bash
cd backend
adk web
```

## Evaluation

```bash
make test
```

The suite verifies alert classification, transaction evidence integrity, tool
calls, memo persistence, status update, task creation, safety language, and
required memo sections.

## Cloud Run

`backend/Dockerfile` and `frontend/Dockerfile` create separate Cloud Run
services. `cloudbuild.yaml` builds and deploys both. Configure these Cloud Build
substitutions before submission:

- `_API_URL`: deployed API URL used by the Next.js build
- `_MCP_SERVER_URL`: authenticated remote MongoDB MCP endpoint
- `_REGION`: target Cloud Run region

Assign the API Cloud Run service a dedicated service account with
`roles/aiplatform.user`. Store `MCP_AUTH_TOKEN` and `API_SHARED_SECRET` in Secret
Manager rather than placing credentials in build configuration. Vertex calls
use the Cloud Run service identity and do not require an API key.

The hosted web service is public for judges. Browser requests go through a
Next.js server proxy with an allowlist and rate limit. The API requires
`API_SHARED_SECRET`, which is stored on both Cloud Run services through Secret
Manager and is never sent to browser JavaScript. See
[`docs/DEPLOYMENT_SECURITY.md`](docs/DEPLOYMENT_SECURITY.md).

## Hackathon Submission

The rules require all of the following:

- A hosted project URL
- A public open-source repository URL
- A complete license file
- An approximately three-minute demo video
- A completed Devpost form and selected MongoDB track

GitHub alone is not sufficient. See
[`docs/SUBMISSION_CHECKLIST.md`](docs/SUBMISSION_CHECKLIST.md) and
[`docs/DEVPOST_SUBMISSION.md`](docs/DEVPOST_SUBMISSION.md).

## Safety

Every memo states:

> Synthetic data only. No final fraud determination. Human review required.

The model is instructed not to make a final fraud or money-laundering
determination and not to recommend a SAR. Output is schema validated and checked
for prohibited language before it reaches the analyst.

## License

Licensed under the [Apache License 2.0](LICENSE).
