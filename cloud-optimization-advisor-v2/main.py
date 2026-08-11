import warnings

from rich.console import Console

from app.services.optimization_service import OptimizationService

console = Console()


def main():
    """
    Cloud Optimization Advisor
    Application Entry Point
    """
    
    warnings.simplefilter("error", UserWarning)
    warnings.filterwarnings("error")

    console.rule(
        "[bold blue]Cloud Optimization Advisor[/bold blue]"
    )

    service = OptimizationService()

    service.optimize()


if __name__ == "__main__":
    main()