"""
Cross-Cloud Cost Optimization
Owner: Stratos (CloudFormation Agent)

Intelligent cost optimization across AWS, GCP, and Azure with
resource right-sizing, reserved instance recommendations,
spot instance management, and cost anomaly detection.
"""

from .engine import (
    CrossCloudCostOptimizer,
    CloudProvider,
    ResourceCategory,
    OptimizationType,
    PricingModel,
    AnomalyType,
    SeverityLevel,
    CostDataPoint,
    ResourceMetrics,
    OptimizationRecommendation,
    CostAnomaly,
    Budget,
    CostReport,
    RightSizingAnalyzer,
    ReservedInstanceAdvisor,
    SpotInstanceManager,
    IdleResourceDetector,
    CostAnomalyDetector,
    BudgetManager,
    cross_cloud_cost_optimizer,
)

__all__ = [
    "CrossCloudCostOptimizer",
    "CloudProvider",
    "ResourceCategory",
    "OptimizationType",
    "PricingModel",
    "AnomalyType",
    "SeverityLevel",
    "CostDataPoint",
    "ResourceMetrics",
    "OptimizationRecommendation",
    "CostAnomaly",
    "Budget",
    "CostReport",
    "RightSizingAnalyzer",
    "ReservedInstanceAdvisor",
    "SpotInstanceManager",
    "IdleResourceDetector",
    "CostAnomalyDetector",
    "BudgetManager",
    "cross_cloud_cost_optimizer",
]
