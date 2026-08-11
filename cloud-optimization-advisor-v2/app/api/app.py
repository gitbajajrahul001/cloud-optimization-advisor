from fastapi import FastAPI

#from app.api.routes.health import router as health_router
from app.api.routes.optimize import router as optimize_router

app = FastAPI(
    title="Cloud Optimization Advisor",
    description="REST API for Azure VM optimization recommendations",
    version="1.0.0",
)

# app.include_router(health_router)
app.include_router(optimize_router)