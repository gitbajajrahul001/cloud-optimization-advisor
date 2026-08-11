from pydantic import BaseModel


class OptimizationSummary(BaseModel):

    virtual_machines_analyzed: int

    recommendations_generated: int

    keep_current_size: int

    resize_recommended: int

    policy_compliant: int

    policy_non_compliant: int

    estimated_monthly_savings: float

    estimated_yearly_savings: float