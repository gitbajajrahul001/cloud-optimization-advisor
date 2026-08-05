from multiprocessing import context

from rich.console import Console

from app.config.configuration_loader import ConfigurationLoader
from app.connectors.azure.authentication_connector import (
    AzureAuthenticationConnector,
)
from app.connectors.azure.blob_storage_connector import (
    BlobStorageConnector,
)
from app.connectors.azure.subscription_connector import (
    SubscriptionConnector,
)
from app.connectors.azure.vm_sku_connector import (
    VmSkuConnector,
)
from app.config.supported_vm_sizes_loader import (
    SupportedVmSizesLoader,
)
from app.sizing.vm_sizing_engine import (
    VmSizingEngine,
)

from app.validation.validation_engine import (
    ValidationEngine,
)

from app.connectors.azure.resource_graph_connector import (
    ResourceGraphConnector,
)

from app.config.policy_loader import PolicyLoader

from app.connectors.azure.virtual_machine_metrics_connector import (
    VirtualMachineMetricsConnector,
)

from app.renderers.console_renderer import ConsoleRenderer

from app.recommendation.recommendation_engine import (
    RecommendationEngine,
)

from app.connectors.azure.pricing_connector import (
    PricingConnector,
)

from app.metadata.metadata_engine import (
    MetadataEngine,
)

from app.knowledge.knowledge_serializer import (
    KnowledgeSerializer,
)

from app.knowledge.knowledge_manager import (
    KnowledgeManager,
)

from app.models.vm_optimization_report import (
    VMOptimizationReport,
)

from app.models.candidate_evaluation import (
    CandidateEvaluation,
)

from app.exporters.knowledge_exporter import (
    KnowledgeExporter,
)

from app.recommendation.recommendation_action import (
    RecommendationAction,
)

from app.core.constants import KnowledgeLevels

from app.aggregation.aggregation_engine import (
    AggregationEngine,
)

from app.models.optimization_summary import (
    OptimizationSummary,
)

from app.recommendation.recommendation_action import (
    RecommendationAction,
)

class OptimizationService:

    def __init__(self):
        self.console = Console()
        
    def load_configuration(self):

        config = ConfigurationLoader.load()

        self.console.print(
            "✓ Configuration loaded successfully.",
            style="green",
        )

        return {
            "config": config
        }
    
    def authenticate(self, context):

        config = context["config"]

        authentication_connector = (
            AzureAuthenticationConnector(
                config["azure"]
            )
        )

        credential = (
            authentication_connector.authenticate()
        )

        blob_storage_connector = (
            BlobStorageConnector(
                credential=credential,
                account_name=config["storage"]["account_name"],
            )
        )

        self.console.print(
            "✓ Successfully authenticated to Azure.",
            style="green",
        )

        context["credential"] = credential
        context["blob_storage_connector"] = (
            blob_storage_connector
        )
    
    def prepare_environment(self, context):

        config = context["config"]
        credential = context["credential"]

  
        ####################################################################
        # Subscriptions
        ####################################################################
        subscription_connector = (
            SubscriptionConnector(
                credential
            )
        )

        subscription_ids = (
            subscription_connector.get_subscription_ids()
        )

        self.console.print(
            f"✓ Found {len(subscription_ids)} subscription(s).",
            style="green",
        )
        
        ####################################################################
        # Supported VM Sizes
        ####################################################################

        supported_vm_sizes = (
            SupportedVmSizesLoader.load()
        )       

            
        ####################################################################
        # Azure VM SKUs
        ####################################################################

        sku_connector = VmSkuConnector(
            credential,
            subscription_ids[0],
        )

        vm_skus = sku_connector.get_vm_skus()

        self.console.print(
            f"✓ Retrieved {len(vm_skus)} Azure VM SKUs.",
            style="green",
        )

        ####################################################################
        # Organization Supported SKUs
        ####################################################################

        sku_lookup = {
            sku.name: sku
            for sku in vm_skus
        }

        supported_skus = [
            sku_lookup[vm_size]
            for vm_size in supported_vm_sizes
            if vm_size in sku_lookup
        ]

        self.console.print(
            f"✓ Loaded {len(supported_skus)} supported VM SKUs.",
            style="green",
        )
        
        
        
        ####################################################################
        # VM Sizing Engine
        ####################################################################

        vm_sizing_engine = (
            VmSizingEngine(
                supported_skus
            )
        )
        validation_engine = (
            ValidationEngine()
        )
        
        ####################################################################
        # Virtual Machine Inventory
        ####################################################################
        resource_graph_connector = (
            ResourceGraphConnector(
                credential,
                subscription_ids,
            )
        )
        virtual_machines = (
            resource_graph_connector.get_virtual_machines()
        )
        self.console.print(
            f"✓ Found {len(virtual_machines)} virtual machine(s).",
            style="green"
        )
    

        if not virtual_machines:
            self.console.print(
                "[yellow]No Azure Virtual Machines found.[/yellow]"
            )
        
        context["supported_skus"] = supported_skus
        context["sku_connector"] = sku_connector
        context["virtual_machines"] = virtual_machines
        context["vm_sizing_engine"] = vm_sizing_engine
        context["validation_engine"] = validation_engine
    
    def optimize_virtual_machines(self, context):
        
        config = context["config"]
        credential = context["credential"]
        blob_storage_connector = context["blob_storage_connector"]

        sku_connector = context["sku_connector"]
        supported_skus = context["supported_skus"]
        vm_sizing_engine = context["vm_sizing_engine"]
        validation_engine = context["validation_engine"]
        virtual_machines = context["virtual_machines"]
    
    
        ####################################################################
        # Recommendation Policies
        ####################################################################
        recommendation_policy = PolicyLoader.load(
            "recommendation_policy"
        )
        self.console.print(
            "✓ Recommendation policy loaded.",
            style="green"
        )
        
        ####################################################################
        # Metadata Configuration
        ####################################################################

        metadata_configuration = ConfigurationLoader.load(
            "metadata_configuration"
        )

        self.console.print(
            "✓ Metadata configuration loaded.",
            style="green",
        )
        
        ####################################################################
        # Metrics Collection
        ####################################################################
        metrics_connector = (
            VirtualMachineMetricsConnector(
                credential,
                config["observation_window"],
                config["log_analytics"]["workspace_id"],
            )
        )
        
        ####################################################################
        # Recommendation Engine
        ####################################################################
        recommendation_engine = RecommendationEngine(
            recommendation_policy
        )
        ####################################################################
        # Pricing Engine
        ####################################################################
        pricing_connector = PricingConnector()
        
        HOURS_PER_MONTH = 730

        ####################################################################
        # Metadata Engine
        ####################################################################

        metadata_engine = MetadataEngine(
            metadata_configuration,
        )
        
        ####################################################################
        # Knowledge Engine
        ####################################################################
        
        knowledge_serializer = (
        KnowledgeSerializer()
        )
        
        knowledge_exporter = (
            KnowledgeExporter(
            )
        )
        
        knowledge_manager = (
        KnowledgeManager(
            knowledge_exporter,
            blob_storage_connector,
            config["storage"],
        )
    )

        ####################################################################
        # Optimization Reports
        ####################################################################

        reports = []

        exported_json_files = []

        for vm in virtual_machines:

            ###############################################################
            # Metrics
            ###############################################################

            metrics = (
                metrics_connector.get_virtual_machine_metrics(
                    vm
                )
            )

            ###############################################################
            # Initial Recommendation
            ###############################################################

            analysis = (
                recommendation_engine.analyze(
                    vm,
                    metrics,
                )
            )

            ###############################################################
            # Report
            ###############################################################

            report = VMOptimizationReport(

                virtual_machine=vm,

                metrics=metrics,

                analysis=analysis,
            )
            
            report.policy_version = recommendation_policy[
                "policy"
            ][
                "version"
            ]

            report.metadata = metadata_engine.extract_metadata(
                vm.tags,
            )
            
            ###############################################################
            # Default Recommendation
            ###############################################################

            analysis.recommended_vm_size = (
                vm.vm_size
            )
            
            if (
                analysis.recommended_vm_size
                ==
                vm.vm_size
            ):

                analysis.final_recommendation = (
                    RecommendationAction.KEEP_CURRENT_SIZE
                )

            else:

                analysis.final_recommendation = (
                    analysis.recommendation
                )

            ###############################################################
            # Candidate Evaluation
            ###############################################################

            current_sku = sku_connector.get_vm_sku_by_name(
                vm.vm_size
            )
            
            approved_sku_names = {

                sku.name

                for sku in supported_skus

            }

            analysis.current_vm_is_policy_compliant = (

                vm.vm_size in approved_sku_names

            )

            if not analysis.current_vm_is_policy_compliant:

                analysis.policy_message = (

                    "Current VM SKU is outside the approved "

                    "enterprise VM catalog."

                )

            if current_sku is None:
                candidates = []
            else:
                candidates = (
                    vm_sizing_engine.get_candidates(
                        current_sku,
                        analysis.recommendation,
                    )
                )

            for candidate in candidates:

                summary = validation_engine.validate(
                    vm,
                    candidate,
                )


                evaluation = CandidateEvaluation(

                    candidate_vm_size=candidate.name,

                    validation_summary=summary,

                    passed_validation=summary.passed,
                )

                analysis.candidate_evaluations.append(
                    evaluation
                )

                if summary.passed:

                    analysis.recommended_vm_size = (
                        candidate.name
                    )

                    break

            ###############################################################
            # Cost Analysis
            ###############################################################

            current_price = pricing_connector.get_vm_price(

                region=vm.location,

                vm_size=vm.vm_size,
            )

            recommended_price = pricing_connector.get_vm_price(

                region=vm.location,

                vm_size=analysis.recommended_vm_size,
            )

            report.cost_analysis.currency = (
                current_price.currency
            )

            report.cost_analysis.current_hourly_cost = (
                current_price.hourly_price
            )

            report.cost_analysis.recommended_hourly_cost = (
                recommended_price.hourly_price
            )

            report.cost_analysis.current_monthly_cost = (
                current_price.hourly_price
                * HOURS_PER_MONTH
            )

            report.cost_analysis.recommended_monthly_cost = (
                recommended_price.hourly_price
                * HOURS_PER_MONTH
            )

            report.cost_analysis.monthly_savings = (
                report.cost_analysis.current_monthly_cost
                -
                report.cost_analysis.recommended_monthly_cost
            )

            report.cost_analysis.yearly_savings = (
                report.cost_analysis.monthly_savings
                * 12
            )
            
            
            knowledge_document = (
                knowledge_serializer.serialize(
                    report,
                )
            )

            output_file = (
                knowledge_manager.publish(
                    knowledge_document,
                    KnowledgeLevels.VM,
                )
            )

            exported_json_files.append(
                output_file
            )

            ###############################################################
            # Store Report
            ###############################################################

            reports.append(
                report
            )
        
        
        ####
        
        self.console.print()

        self.console.print(
            "[bold]Policy Assessment[/bold]"
        )

        if reports:
            last_analysis = reports[-1].analysis

            if last_analysis.current_vm_is_policy_compliant:

                self.console.print(
                    "    Status: [green]Compliant[/green]"
                )

            else:

                self.console.print(
                    "    Status: [yellow]Outside Approved Catalog[/yellow]"
                )

                self.console.print(
                    f"    Reason: {last_analysis.policy_message}"
                )

        self.console.print(
            f"✓ Exported {len(exported_json_files)} JSON knowledge document(s).",
            style="green",
        )

        self.console.print(
            f"✓ Uploaded {len(exported_json_files)} knowledge document(s) to Azure Blob Storage.",
            style="green",
        )
        
        context["reports"] = reports
        context["exported_json_files"] = exported_json_files
        context["knowledge_manager"] = knowledge_manager
    
    def aggregate_results(self, context):       
    
    
    ###############################################################
    # Aggregation Engine
    ###############################################################
        
        exported_json_files = context["exported_json_files"]

        knowledge_manager = context["knowledge_manager"]

        aggregation_engine = AggregationEngine()
        
        (
            resource_group_documents,
            subscription_documents,
            enterprise_document,
        ) = aggregation_engine.run(
            exported_json_files,
        )
        
        for resource_group_document in resource_group_documents:

            knowledge_manager.publish(

                resource_group_document.model_dump(),

                KnowledgeLevels.RESOURCE_GROUP,
            )
        
        for subscription_document in subscription_documents:

            knowledge_manager.publish(

                subscription_document.model_dump(),

                KnowledgeLevels.SUBSCRIPTION,
            )
        
        knowledge_manager.publish(

            enterprise_document.model_dump(),

            KnowledgeLevels.ENTERPRISE,
        )
    
    def summarize_results(self, context):

        reports = context["reports"]

        summary = OptimizationSummary(

            virtual_machines_analyzed=len(reports),

            recommendations_generated=len(reports),

            keep_current_size=0,

            resize_recommended=0,

            policy_compliant=0,

            policy_non_compliant=0,

            estimated_monthly_savings=0,

            estimated_yearly_savings=0,
        )

        for report in reports:

            if report.analysis.current_vm_is_policy_compliant:
                summary.policy_compliant += 1
            else:
                summary.policy_non_compliant += 1

            if (
                report.analysis.final_recommendation
                == RecommendationAction.KEEP_CURRENT_SIZE
            ):
                summary.keep_current_size += 1
            else:
                summary.resize_recommended += 1

            summary.estimated_monthly_savings += (
                report.cost_analysis.monthly_savings
            )

            summary.estimated_yearly_savings += (
                report.cost_analysis.yearly_savings
            )

        context["summary"] = summary
    
    
    def optimize(self):

        context = self.load_configuration()

        self.authenticate(context)

        self.prepare_environment(context)
        
        self.optimize_virtual_machines(context)
        
        if context["reports"]:
            self.aggregate_results(context)
        
        self.summarize_results(context)
        
        return context

