from fastapi import APIRouter

from app.services.optimization_service import OptimizationService
from app.models.optimization_response import OptimizationResponse

router = APIRouter()


@router.post(
    "/optimize",
    response_model=OptimizationResponse,
)
def optimize():

    service = OptimizationService()

    context = service.optimize()

    return OptimizationResponse(
        success=True,
        summary=context["summary"],
    )