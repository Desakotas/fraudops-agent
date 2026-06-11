from __future__ import annotations

import hmac

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.dependencies import get_gateway, get_settings, get_workflow
from app.models import DecisionRequest, DecisionResult, InvestigationResult
from app.repository import DataGateway
from app.workflow import FraudOpsWorkflow

settings = get_settings()
if settings.hosted_mode and not settings.api_shared_secret:
    raise RuntimeError("API_SHARED_SECRET is required when HOSTED_MODE=true")

app = FastAPI(
    title="FraudOps Agent API",
    version="0.1.0",
    description="Approval-gated synthetic financial alert review workflow.",
    docs_url=None if settings.hosted_mode else "/docs",
    redoc_url=None if settings.hosted_mode else "/redoc",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(
        {
            settings.frontend_origin,
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        }
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def require_server_proxy(request, call_next):
    protected = (
        request.url.path.startswith("/api/")
        and request.url.path != "/api/health"
    )
    if protected and settings.api_shared_secret:
        supplied = request.headers.get("X-FraudOps-Proxy-Token", "")
        if not hmac.compare_digest(supplied, settings.api_shared_secret):
            return JSONResponse(
                status_code=401,
                content={"detail": "Request must use the FraudOps web proxy"},
            )
    return await call_next(request)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {
        "status": "ok",
        "data_mode": settings.data_mode,
        "gemini_model": settings.gemini_model,
        "genai_backend": settings.genai_backend,
    }


@app.get("/api/alerts")
async def list_alerts(
    gateway: DataGateway = Depends(get_gateway),
) -> list[dict]:
    return await gateway.list_alerts()


@app.get("/api/alerts/{alert_id}/context")
async def alert_context(
    alert_id: str,
    workflow: FraudOpsWorkflow = Depends(get_workflow),
):
    return await workflow.get_context(alert_id)


@app.post(
    "/api/alerts/{alert_id}/investigate",
    response_model=InvestigationResult,
)
async def investigate(
    alert_id: str,
    workflow: FraudOpsWorkflow = Depends(get_workflow),
) -> InvestigationResult:
    return await workflow.investigate(alert_id)


@app.get(
    "/api/cases/{case_id}/draft",
    response_model=InvestigationResult,
)
async def get_draft(
    case_id: str,
    workflow: FraudOpsWorkflow = Depends(get_workflow),
) -> InvestigationResult:
    return workflow.get_draft(case_id)


@app.post(
    "/api/cases/{case_id}/decision",
    response_model=DecisionResult,
)
async def decide(
    case_id: str,
    request: DecisionRequest,
    workflow: FraudOpsWorkflow = Depends(get_workflow),
) -> DecisionResult:
    return await workflow.decide(
        case_id, request.action, request.memo, request.tasks
    )


@app.get("/api/cases/{case_id}")
async def get_case(
    case_id: str,
    gateway: DataGateway = Depends(get_gateway),
):
    case = await gateway.get_case(case_id)
    return case or {"case_id": case_id, "status": "NOT_FOUND"}


@app.post("/api/demo/reset")
async def reset_demo(
    gateway: DataGateway = Depends(get_gateway),
) -> dict[str, str]:
    if settings.hosted_mode or settings.data_mode != "synthetic":
        return JSONResponse(status_code=404, content={"detail": "Not found"})
    await gateway.reset()
    get_workflow()._drafts.clear()
    return {"status": "reset"}
