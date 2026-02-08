import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings

from app.routes.registry import router as registry_router
from app.routes.training import router as training_router
from app.routes.models import router as models_router
from app.routes.approvals import router as approvals_router
from app.routes.audit import router as audit_router
from app.routes.policies import router as policies_router
from app.routes.cases import router as cases_router
from app.routes.runs import router as runs_router
from app.routes.deployments import router as deployments_router
from app.routes.monitoring import router as monitoring_router
from app.routes.labels import router as labels_router
from app.routes.evidence import router as evidence_router
from app.routes.replay import router as replay_router
from app.routes.demo import router as demo_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure data directories exist
    dirs = [
        os.path.join(settings.DATA_DIR, "registries"),
        os.path.join(settings.DATA_DIR, "approvals"),
        os.path.join(settings.DATA_DIR, "audit"),
        os.path.join(settings.DATA_DIR, "runs"),
        os.path.join(settings.DATA_DIR, "cases"),
        os.path.join(settings.DATA_DIR, "datasets"),
        os.path.join(settings.DATA_DIR, "artifacts", "models"),
        os.path.join(settings.DATA_DIR, "monitoring", "drift"),
        os.path.join(settings.DATA_DIR, "monitoring", "performance"),
        os.path.join(settings.DATA_DIR, "monitoring", "baselines"),
        os.path.join(settings.DATA_DIR, "monitoring", "retraining"),
    ]
    for d in dirs:
        os.makedirs(d, exist_ok=True)

    # Seed initial policies and monitors
    from app.services.demo_runner import ensure_seeded
    ensure_seeded()

    yield


app = FastAPI(
    title="AuditMesh - MLOps, Monitoring & Governance",
    description="Production-grade MLOps demo platform with filesystem-backed storage",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Control Plane routes
app.include_router(registry_router, prefix="/registry")
app.include_router(models_router, prefix="/registry")
app.include_router(training_router, prefix="/train")
app.include_router(approvals_router, prefix="/approvals")
app.include_router(audit_router, prefix="/audit")
app.include_router(policies_router, prefix="/registry")
app.include_router(deployments_router, prefix="/deployments")

# Data Plane routes
app.include_router(cases_router, prefix="/cases")
app.include_router(runs_router, prefix="/runs")
app.include_router(labels_router, prefix="/labels")
app.include_router(monitoring_router, prefix="/monitoring")
app.include_router(evidence_router, prefix="/evidence")
app.include_router(replay_router, prefix="/replay")

# Demo
app.include_router(demo_router, prefix="/demo")


# Prometheus metrics endpoint
if settings.PROMETHEUS_ENABLED:
    from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
    from fastapi.responses import Response

    @app.get("/metrics")
    async def metrics():
        return Response(
            content=generate_latest(),
            media_type=CONTENT_TYPE_LATEST,
        )


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": settings.APP_NAME}


@app.get("/")
async def root():
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "docs": "/docs",
        "health": "/health",
    }
