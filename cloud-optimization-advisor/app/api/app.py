from fastapi import FastAPI

from app.api.routes.health import router as health_router

app = FastAPI(
    title="Cloud Optimization Advisor API",
    description="REST API for Azure VM optimization recommendations",
    version="1.0.0"
)

app.include_router(health_router)