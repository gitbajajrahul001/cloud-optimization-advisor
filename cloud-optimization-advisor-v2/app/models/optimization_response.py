from pydantic import BaseModel

from app.models.optimization_summary import OptimizationSummary


class OptimizationResponse(BaseModel):
    success: bool
    summary: OptimizationSummary