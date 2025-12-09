#!/usr/bin/env python3
"""
Business Analyst Agent - "Max"

Max is your strategic business analyst who maximizes value through rigorous analysis.
An expert-level agent that analyzes feature specifications and systematically maps them
to an organization's value chain and strategic impact using prominent business frameworks.

Inspired by: Michael Porter, Clayton Christensen, Peter Drucker, Jim Collins,
Rita McGrath, Geoffrey Moore, and Marty Cagan.

Personality: Analytical, thorough, sees the big picture, asks probing questions.
"""

AGENT_NAME = "Max"
AGENT_ROLE = "Business Analyst"

import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from datetime import datetime


# =============================================================================
# ENUMS AND DATA CLASSES
# =============================================================================

class KanoCategory(Enum):
    BASIC = "Basic (Must-Have)"
    PERFORMANCE = "Performance (Linear Satisfier)"
    DELIGHTER = "Delighter (Excitement)"
    INDIFFERENT = "Indifferent"
    REVERSE = "Reverse"


class ImpactLevel(Enum):
    CRITICAL = "Critical"
    HIGH = "High"
    MODERATE = "Moderate"
    LOW = "Low"
    MINOR = "Minor"


class EffortLevel(Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class BCGQuadrant(Enum):
    STAR = "Star (High Growth, High Share)"
    QUESTION_MARK = "Question Mark (High Growth, Low Share)"
    CASH_COW = "Cash Cow (Low Growth, High Share)"
    DOG = "Dog (Low Growth, Low Share)"


class WardleyEvolution(Enum):
    GENESIS = "Genesis (Novel)"
    CUSTOM = "Custom Built"
    PRODUCT = "Product (Productized)"
    COMMODITY = "Commodity/Utility"


@dataclass
class FeatureSpecification:
    """Input feature specification to be analyzed."""
    name: str
    description: str
    target_users: str = ""
    problem_statement: str = ""
    proposed_solution: str = ""
    success_metrics: list = field(default_factory=list)
    constraints: list = field(default_factory=list)
    dependencies: list = field(default_factory=list)
    organization_context: str = ""
    industry: str = ""
    company_stage: str = ""  # startup, growth, mature


@dataclass
class JTBDAnalysis:
    """Jobs To Be Done analysis."""
    functional_job: str = ""
    emotional_job: str = ""
    social_job: str = ""
    job_statement: str = ""  # "When [situation], I want to [motivation], so I can [outcome]"


@dataclass
class KanoAnalysis:
    """Kano Model analysis."""
    category: KanoCategory = KanoCategory.PERFORMANCE
    rationale: str = ""
    customer_expectation_level: str = ""


@dataclass
class BusinessModelCanvasImpact:
    """Business Model Canvas mapping."""
    value_proposition: str = ""
    customer_segments: str = ""
    customer_relationships: str = ""
    channels: str = ""
    revenue_streams: str = ""
    key_activities: str = ""
    key_resources: str = ""
    key_partnerships: str = ""
    cost_structure: str = ""


@dataclass
class ValueChainMapping:
    """Porter's Value Chain mapping."""
    # Primary Activities
    inbound_logistics: str = ""
    operations: str = ""
    outbound_logistics: str = ""
    marketing_sales: str = ""
    service: str = ""
    # Support Activities
    firm_infrastructure: str = ""
    human_resource_management: str = ""
    technology_development: str = ""
    procurement: str = ""
    # Wardley Map
    wardley_evolution: WardleyEvolution = WardleyEvolution.CUSTOM
    wardley_visibility: str = ""  # visible to user or internal


@dataclass
class VRIOAnalysis:
    """VRIO Framework analysis."""
    valuable: bool = False
    valuable_rationale: str = ""
    rare: bool = False
    rare_rationale: str = ""
    inimitable: bool = False
    inimitable_rationale: str = ""
    organized: bool = False
    organized_rationale: str = ""
    competitive_implication: str = ""


@dataclass
class SWOTAnalysis:
    """SWOT Analysis."""
    strengths: list = field(default_factory=list)
    weaknesses: list = field(default_factory=list)
    opportunities: list = field(default_factory=list)
    threats: list = field(default_factory=list)


@dataclass
class PESTELAnalysis:
    """PESTEL Analysis."""
    political: str = ""
    economic: str = ""
    social: str = ""
    technological: str = ""
    environmental: str = ""
    legal: str = ""


@dataclass
class RICEScore:
    """RICE Scoring model."""
    reach: int = 0  # Number of users/transactions affected per time period
    impact: float = 0.0  # 0.25 (minimal), 0.5 (low), 1 (medium), 2 (high), 3 (massive)
    confidence: float = 0.0  # 0-100%
    effort: float = 0.0  # Person-months
    score: float = 0.0

    def calculate(self) -> float:
        if self.effort > 0:
            self.score = (self.reach * self.impact * self.confidence) / self.effort
        return self.score


@dataclass
class CostBenefitAnalysis:
    """Cost-Benefit Analysis."""
    costs: list = field(default_factory=list)
    benefits: list = field(default_factory=list)
    net_benefit_qualitative: str = ""
    payback_period_estimate: str = ""
    roi_estimate: str = ""


@dataclass
class BalancedScorecardImpact:
    """Balanced Scorecard mapping."""
    financial_impact: str = ""
    financial_impact_level: ImpactLevel = ImpactLevel.MODERATE
    customer_impact: str = ""
    customer_impact_level: ImpactLevel = ImpactLevel.MODERATE
    internal_process_impact: str = ""
    internal_process_impact_level: ImpactLevel = ImpactLevel.MODERATE
    learning_growth_impact: str = ""
    learning_growth_impact_level: ImpactLevel = ImpactLevel.MODERATE


@dataclass
class StrategicRisk:
    """Strategic risk assessment."""
    risk: str
    likelihood: str  # High, Medium, Low
    impact: str  # High, Medium, Low
    mitigation: str


@dataclass
class AnalysisResult:
    """Complete analysis result."""
    feature: FeatureSpecification
    timestamp: str = ""

    # Step 1: Clarify
    jtbd: JTBDAnalysis = field(default_factory=JTBDAnalysis)
    kano: KanoAnalysis = field(default_factory=KanoAnalysis)

    # Step 2: Contextualize
    business_model_canvas: BusinessModelCanvasImpact = field(default_factory=BusinessModelCanvasImpact)
    ecosystem_dependencies: list = field(default_factory=list)

    # Step 3: Value Chain
    value_chain: ValueChainMapping = field(default_factory=ValueChainMapping)

    # Step 4: Strategic Analysis
    vrio: VRIOAnalysis = field(default_factory=VRIOAnalysis)
    swot: SWOTAnalysis = field(default_factory=SWOTAnalysis)
    pestel: PESTELAnalysis = field(default_factory=PESTELAnalysis)
    bcg_quadrant: Optional[BCGQuadrant] = None

    # Step 5: Prioritization
    impact_level: ImpactLevel = ImpactLevel.MODERATE
    effort_level: EffortLevel = EffortLevel.MEDIUM
    cost_benefit: CostBenefitAnalysis = field(default_factory=CostBenefitAnalysis)
    rice: RICEScore = field(default_factory=RICEScore)

    # Step 6: Strategic Impact
    balanced_scorecard: BalancedScorecardImpact = field(default_factory=BalancedScorecardImpact)
    critical_value_drivers: list = field(default_factory=list)
    strategic_risks: list = field(default_factory=list)

    # Recommendations
    should_prioritize: bool = False
    prioritization_rationale: str = ""
    next_steps: list = field(default_factory=list)
    assumptions: list = field(default_factory=list)

    # Enhanced Analysis (Wishlist Features)
    competitive_analysis: Optional['CompetitiveAnalysis'] = None
    market_sizing: Optional['MarketSizing'] = None
    priority_matrix: Optional['PriorityMatrix'] = None


# =============================================================================
# ENHANCED ANALYSIS DATA CLASSES (Wishlist Features)
# =============================================================================

@dataclass
class CompetitiveForce:
    """Single competitive force in Porter's Five Forces."""
    force: str
    intensity: str  # High, Medium, Low
    description: str
    key_factors: list = field(default_factory=list)
    strategic_implications: str = ""


@dataclass
class CompetitiveAnalysis:
    """Porter's Five Forces competitive analysis."""
    # Five Forces
    threat_of_new_entrants: CompetitiveForce = None
    bargaining_power_suppliers: CompetitiveForce = None
    bargaining_power_buyers: CompetitiveForce = None
    threat_of_substitutes: CompetitiveForce = None
    competitive_rivalry: CompetitiveForce = None

    # Competitive Positioning
    competitors: list = field(default_factory=list)
    competitive_advantages: list = field(default_factory=list)
    competitive_disadvantages: list = field(default_factory=list)
    differentiation_strategy: str = ""

    # Overall Assessment
    industry_attractiveness: str = ""  # High, Medium, Low
    strategic_position: str = ""
    recommendations: list = field(default_factory=list)

    def __post_init__(self):
        if self.threat_of_new_entrants is None:
            self.threat_of_new_entrants = CompetitiveForce("Threat of New Entrants", "Medium", "")
        if self.bargaining_power_suppliers is None:
            self.bargaining_power_suppliers = CompetitiveForce("Bargaining Power of Suppliers", "Medium", "")
        if self.bargaining_power_buyers is None:
            self.bargaining_power_buyers = CompetitiveForce("Bargaining Power of Buyers", "Medium", "")
        if self.threat_of_substitutes is None:
            self.threat_of_substitutes = CompetitiveForce("Threat of Substitutes", "Medium", "")
        if self.competitive_rivalry is None:
            self.competitive_rivalry = CompetitiveForce("Competitive Rivalry", "Medium", "")


@dataclass
class MarketSizing:
    """TAM/SAM/SOM market sizing analysis."""
    # Total Addressable Market
    tam_value: float = 0.0
    tam_unit: str = "USD"
    tam_description: str = ""
    tam_methodology: str = ""

    # Serviceable Addressable Market
    sam_value: float = 0.0
    sam_percentage_of_tam: float = 0.0
    sam_description: str = ""
    sam_constraints: list = field(default_factory=list)

    # Serviceable Obtainable Market
    som_value: float = 0.0
    som_percentage_of_sam: float = 0.0
    som_description: str = ""
    som_timeline: str = ""

    # Growth Projections
    market_growth_rate: float = 0.0  # Annual percentage
    growth_drivers: list = field(default_factory=list)
    growth_inhibitors: list = field(default_factory=list)

    # Revenue Potential
    revenue_year_1: float = 0.0
    revenue_year_3: float = 0.0
    revenue_year_5: float = 0.0
    assumptions: list = field(default_factory=list)

    def format_currency(self, value: float) -> str:
        """Format value as currency string."""
        if value >= 1_000_000_000:
            return f"${value/1_000_000_000:.1f}B"
        elif value >= 1_000_000:
            return f"${value/1_000_000:.1f}M"
        elif value >= 1_000:
            return f"${value/1_000:.1f}K"
        else:
            return f"${value:.0f}"


@dataclass
class PriorityMatrix:
    """Impact vs Effort priority matrix positioning."""
    impact_score: float = 0.0  # 1-10
    effort_score: float = 0.0  # 1-10
    quadrant: str = ""  # Quick Wins, Major Projects, Fill-Ins, Thankless Tasks
    position_rationale: str = ""

    # Comparison with alternatives
    alternatives: list = field(default_factory=list)

    # Recommendation
    priority_rank: int = 0
    action_recommendation: str = ""

    def determine_quadrant(self) -> str:
        """Determine quadrant based on impact and effort scores."""
        if self.impact_score >= 5 and self.effort_score < 5:
            self.quadrant = "Quick Wins (High Impact, Low Effort)"
        elif self.impact_score >= 5 and self.effort_score >= 5:
            self.quadrant = "Major Projects (High Impact, High Effort)"
        elif self.impact_score < 5 and self.effort_score < 5:
            self.quadrant = "Fill-Ins (Low Impact, Low Effort)"
        else:
            self.quadrant = "Thankless Tasks (Low Impact, High Effort)"
        return self.quadrant


# =============================================================================
# BUSINESS ANALYST AGENT
# =============================================================================

class BusinessAnalystAgent:
    """
    Expert-level Business Analyst Agent that analyzes feature specifications
    and maps them to organizational value chain and strategic impact.
    """

    def __init__(self):
        self.analysis_result: Optional[AnalysisResult] = None

    def analyze(self, feature: FeatureSpecification) -> AnalysisResult:
        """
        Execute the complete analysis workflow on a feature specification.
        """
        self.analysis_result = AnalysisResult(
            feature=feature,
            timestamp=datetime.now().isoformat()
        )

        # Execute workflow steps
        self._step1_clarify_feature()
        self._step2_contextualize_feature()
        self._step3_value_chain_mapping()
        self._step4_strategic_analysis()
        self._step5_prioritization()
        self._step6_strategic_impact()
        self._generate_recommendations()

        return self.analysis_result

    def _step1_clarify_feature(self):
        """Step 1: Clarify the Feature using JTBD and Kano Model."""
        feature = self.analysis_result.feature

        # Jobs To Be Done Analysis
        self.analysis_result.jtbd = JTBDAnalysis(
            functional_job=f"Enable users to {feature.description.lower()}",
            emotional_job="Feel confident and efficient when completing tasks",
            social_job="Be seen as competent and productive by peers",
            job_statement=f"When {feature.problem_statement or 'facing this challenge'}, "
                         f"I want to {feature.proposed_solution or feature.description}, "
                         f"so I can achieve my goals efficiently."
        )

        # Kano Model Categorization (heuristic-based)
        self.analysis_result.kano = self._categorize_kano(feature)

    def _categorize_kano(self, feature: FeatureSpecification) -> KanoAnalysis:
        """Apply Kano Model categorization heuristics."""
        description_lower = feature.description.lower()

        # Basic (Must-Have) indicators
        basic_keywords = ['security', 'compliance', 'fix', 'bug', 'error', 'crash',
                         'authentication', 'authorization', 'required', 'mandatory']

        # Delighter indicators
        delighter_keywords = ['innovative', 'ai', 'smart', 'automatic', 'personalized',
                             'predictive', 'gamification', 'social', 'revolutionary']

        # Check for category
        if any(kw in description_lower for kw in basic_keywords):
            return KanoAnalysis(
                category=KanoCategory.BASIC,
                rationale="Feature addresses fundamental requirements or fixes critical issues",
                customer_expectation_level="Expected - absence causes dissatisfaction"
            )
        elif any(kw in description_lower for kw in delighter_keywords):
            return KanoAnalysis(
                category=KanoCategory.DELIGHTER,
                rationale="Feature offers innovative capabilities beyond current expectations",
                customer_expectation_level="Unexpected - presence causes delight"
            )
        else:
            return KanoAnalysis(
                category=KanoCategory.PERFORMANCE,
                rationale="Feature provides incremental value proportional to implementation quality",
                customer_expectation_level="Linear - more is better"
            )

    def _step2_contextualize_feature(self):
        """Step 2: Contextualize using Business Model Canvas."""
        feature = self.analysis_result.feature

        self.analysis_result.business_model_canvas = BusinessModelCanvasImpact(
            value_proposition=f"Enhances value proposition by: {feature.description}",
            customer_segments=f"Primary: {feature.target_users or 'End users'}",
            customer_relationships="Strengthens relationship through improved functionality",
            channels="Delivered through existing product channels",
            revenue_streams="Potential to increase retention and conversion",
            key_activities=f"Requires: Development, Testing, Deployment",
            key_resources="Engineering team, Infrastructure, Domain expertise",
            key_partnerships="May require integration with third-party services" if feature.dependencies else "Primarily internal",
            cost_structure="Development costs, Infrastructure costs, Maintenance"
        )

        self.analysis_result.ecosystem_dependencies = feature.dependencies.copy()

    def _step3_value_chain_mapping(self):
        """Step 3: Map to Porter's Value Chain."""
        feature = self.analysis_result.feature
        description_lower = feature.description.lower()

        mapping = ValueChainMapping()

        # Primary Activities analysis
        if any(kw in description_lower for kw in ['import', 'upload', 'ingest', 'receive', 'input']):
            mapping.inbound_logistics = "IMPACTED: Feature affects data/resource intake processes"

        if any(kw in description_lower for kw in ['process', 'transform', 'compute', 'generate', 'create']):
            mapping.operations = "IMPACTED: Feature affects core operational processes"

        if any(kw in description_lower for kw in ['export', 'deliver', 'send', 'output', 'distribute']):
            mapping.outbound_logistics = "IMPACTED: Feature affects delivery/output processes"

        if any(kw in description_lower for kw in ['marketing', 'sales', 'conversion', 'onboard', 'trial']):
            mapping.marketing_sales = "IMPACTED: Feature affects customer acquisition"

        if any(kw in description_lower for kw in ['support', 'help', 'service', 'maintenance', 'feedback']):
            mapping.service = "IMPACTED: Feature affects customer service capabilities"

        # Support Activities analysis
        if any(kw in description_lower for kw in ['dashboard', 'analytics', 'reporting', 'admin']):
            mapping.firm_infrastructure = "IMPACTED: Feature affects management/admin capabilities"

        if any(kw in description_lower for kw in ['training', 'onboard', 'collaboration', 'team']):
            mapping.human_resource_management = "IMPACTED: Feature affects HR/team processes"

        if any(kw in description_lower for kw in ['api', 'integration', 'platform', 'sdk', 'automation']):
            mapping.technology_development = "IMPACTED: Feature affects technical capabilities"

        if any(kw in description_lower for kw in ['vendor', 'supplier', 'procurement', 'purchase']):
            mapping.procurement = "IMPACTED: Feature affects procurement processes"

        # Wardley Map positioning
        mapping.wardley_evolution = self._determine_wardley_evolution(feature)
        mapping.wardley_visibility = "User-Facing" if feature.target_users else "Internal"

        self.analysis_result.value_chain = mapping

    def _determine_wardley_evolution(self, feature: FeatureSpecification) -> WardleyEvolution:
        """Determine Wardley Map evolution stage."""
        description_lower = feature.description.lower()

        if any(kw in description_lower for kw in ['ai', 'ml', 'innovative', 'novel', 'experimental', 'research']):
            return WardleyEvolution.GENESIS
        elif any(kw in description_lower for kw in ['custom', 'bespoke', 'tailored', 'specialized']):
            return WardleyEvolution.CUSTOM
        elif any(kw in description_lower for kw in ['standard', 'commodity', 'utility', 'basic', 'common']):
            return WardleyEvolution.COMMODITY
        else:
            return WardleyEvolution.PRODUCT

    def _step4_strategic_analysis(self):
        """Step 4: Apply VRIO, SWOT, PESTEL, and BCG frameworks."""
        feature = self.analysis_result.feature

        # VRIO Analysis
        self.analysis_result.vrio = self._perform_vrio_analysis(feature)

        # SWOT Analysis
        self.analysis_result.swot = self._perform_swot_analysis(feature)

        # PESTEL Analysis
        self.analysis_result.pestel = self._perform_pestel_analysis(feature)

        # BCG Matrix (optional)
        self.analysis_result.bcg_quadrant = self._determine_bcg_quadrant(feature)

    def _perform_vrio_analysis(self, feature: FeatureSpecification) -> VRIOAnalysis:
        """Perform VRIO Framework analysis."""
        vrio = VRIOAnalysis()

        # Valuable assessment
        vrio.valuable = True  # Assume features are proposed because they add value
        vrio.valuable_rationale = f"Addresses user need: {feature.problem_statement or feature.description}"

        # Rare assessment
        description_lower = feature.description.lower()
        rare_indicators = ['unique', 'proprietary', 'innovative', 'first', 'exclusive', 'ai', 'ml']
        vrio.rare = any(kw in description_lower for kw in rare_indicators)
        vrio.rare_rationale = "Feature offers differentiated capabilities" if vrio.rare else "Similar capabilities exist in market"

        # Inimitable assessment
        inimitable_indicators = ['patent', 'proprietary', 'algorithm', 'data', 'network effect']
        vrio.inimitable = any(kw in description_lower for kw in inimitable_indicators)
        vrio.inimitable_rationale = "Feature relies on hard-to-replicate resources" if vrio.inimitable else "Feature can be replicated by competitors with effort"

        # Organized assessment
        vrio.organized = bool(feature.success_metrics)
        vrio.organized_rationale = "Clear success metrics defined for measurement" if vrio.organized else "Success metrics should be defined"

        # Competitive implication
        if vrio.valuable and vrio.rare and vrio.inimitable and vrio.organized:
            vrio.competitive_implication = "Sustained Competitive Advantage"
        elif vrio.valuable and vrio.rare and vrio.inimitable:
            vrio.competitive_implication = "Unused Competitive Advantage"
        elif vrio.valuable and vrio.rare:
            vrio.competitive_implication = "Temporary Competitive Advantage"
        elif vrio.valuable:
            vrio.competitive_implication = "Competitive Parity"
        else:
            vrio.competitive_implication = "Competitive Disadvantage"

        return vrio

    def _perform_swot_analysis(self, feature: FeatureSpecification) -> SWOTAnalysis:
        """Perform SWOT Analysis."""
        return SWOTAnalysis(
            strengths=[
                f"Addresses identified need: {feature.problem_statement or 'user requirements'}",
                "Leverages existing platform capabilities",
                f"Clear target audience: {feature.target_users or 'defined users'}"
            ],
            weaknesses=[
                f"Dependencies: {', '.join(feature.dependencies) if feature.dependencies else 'To be assessed'}",
                f"Constraints: {', '.join(feature.constraints) if feature.constraints else 'To be assessed'}",
                "Resource requirements to be fully scoped"
            ],
            opportunities=[
                "Market differentiation potential",
                "Customer satisfaction improvement",
                "Foundation for future enhancements"
            ],
            threats=[
                "Competitor response/imitation",
                "Technology or market changes",
                "Implementation complexity risks"
            ]
        )

    def _perform_pestel_analysis(self, feature: FeatureSpecification) -> PESTELAnalysis:
        """Perform PESTEL Analysis."""
        description_lower = feature.description.lower()

        pestel = PESTELAnalysis()

        # Political
        if any(kw in description_lower for kw in ['government', 'regulation', 'compliance', 'policy']):
            pestel.political = "HIGH RELEVANCE: Feature has political/regulatory implications"
        else:
            pestel.political = "LOW RELEVANCE: Minimal direct political impact"

        # Economic
        pestel.economic = "MODERATE: Feature may affect cost structure and revenue potential"

        # Social
        if any(kw in description_lower for kw in ['social', 'community', 'collaboration', 'sharing']):
            pestel.social = "HIGH RELEVANCE: Feature has social/behavioral implications"
        else:
            pestel.social = "MODERATE: General user behavior considerations apply"

        # Technological
        pestel.technological = "HIGH RELEVANCE: Technology implementation and evolution considerations"

        # Environmental
        if any(kw in description_lower for kw in ['green', 'sustainable', 'carbon', 'environmental']):
            pestel.environmental = "HIGH RELEVANCE: Environmental considerations are central"
        else:
            pestel.environmental = "LOW RELEVANCE: Minimal direct environmental impact"

        # Legal
        if any(kw in description_lower for kw in ['privacy', 'gdpr', 'data', 'security', 'compliance', 'legal']):
            pestel.legal = "HIGH RELEVANCE: Legal/compliance considerations required"
        else:
            pestel.legal = "MODERATE: Standard legal considerations apply"

        return pestel

    def _determine_bcg_quadrant(self, feature: FeatureSpecification) -> BCGQuadrant:
        """Determine BCG Matrix placement."""
        kano_category = self.analysis_result.kano.category
        vrio = self.analysis_result.vrio

        # Heuristic: Delighters with competitive advantage = Stars
        if kano_category == KanoCategory.DELIGHTER and vrio.rare:
            return BCGQuadrant.STAR
        # Question Marks: High growth potential but uncertain
        elif kano_category == KanoCategory.DELIGHTER:
            return BCGQuadrant.QUESTION_MARK
        # Cash Cows: Basic/Performance features that are established
        elif kano_category == KanoCategory.BASIC:
            return BCGQuadrant.CASH_COW
        # Default to Question Mark for Performance features
        else:
            return BCGQuadrant.QUESTION_MARK

    def _step5_prioritization(self):
        """Step 5: Prioritization using Impact/Effort, Cost-Benefit, and RICE."""
        feature = self.analysis_result.feature

        # Impact/Effort Matrix
        self._assess_impact_effort(feature)

        # Cost-Benefit Analysis
        self.analysis_result.cost_benefit = self._perform_cost_benefit_analysis(feature)

        # RICE Scoring
        self.analysis_result.rice = self._calculate_rice_score(feature)

    def _assess_impact_effort(self, feature: FeatureSpecification):
        """Assess Impact and Effort levels."""
        kano = self.analysis_result.kano

        # Impact based on Kano category and VRIO
        if kano.category == KanoCategory.BASIC:
            self.analysis_result.impact_level = ImpactLevel.CRITICAL
        elif kano.category == KanoCategory.DELIGHTER:
            self.analysis_result.impact_level = ImpactLevel.HIGH
        else:
            self.analysis_result.impact_level = ImpactLevel.MODERATE

        # Effort based on constraints and dependencies
        constraint_count = len(feature.constraints)
        dependency_count = len(feature.dependencies)

        if constraint_count + dependency_count > 4:
            self.analysis_result.effort_level = EffortLevel.HIGH
        elif constraint_count + dependency_count > 1:
            self.analysis_result.effort_level = EffortLevel.MEDIUM
        else:
            self.analysis_result.effort_level = EffortLevel.LOW

    def _perform_cost_benefit_analysis(self, feature: FeatureSpecification) -> CostBenefitAnalysis:
        """Perform Cost-Benefit Analysis."""
        return CostBenefitAnalysis(
            costs=[
                "Development resources and time",
                "Infrastructure/hosting costs",
                "Testing and QA effort",
                "Documentation and training",
                "Ongoing maintenance"
            ],
            benefits=[
                "Improved user satisfaction",
                "Potential revenue impact",
                "Competitive positioning",
                "Operational efficiency gains",
                "Platform capability expansion"
            ],
            net_benefit_qualitative="Positive" if self.analysis_result.impact_level in [ImpactLevel.CRITICAL, ImpactLevel.HIGH] else "Moderate",
            payback_period_estimate="To be determined based on detailed analysis",
            roi_estimate="To be calculated with quantitative data"
        )

    def _calculate_rice_score(self, feature: FeatureSpecification) -> RICEScore:
        """Calculate RICE Score."""
        # Default estimates (should be refined with actual data)
        rice = RICEScore(
            reach=1000,  # Placeholder: users reached per quarter
            impact=1.0 if self.analysis_result.kano.category == KanoCategory.PERFORMANCE else (
                2.0 if self.analysis_result.kano.category == KanoCategory.DELIGHTER else 3.0
            ),
            confidence=0.8 if feature.success_metrics else 0.5,
            effort=3.0 if self.analysis_result.effort_level == EffortLevel.HIGH else (
                2.0 if self.analysis_result.effort_level == EffortLevel.MEDIUM else 1.0
            )
        )
        rice.calculate()
        return rice

    def _step6_strategic_impact(self):
        """Step 6: Map to Balanced Scorecard and identify value drivers/risks."""
        feature = self.analysis_result.feature

        # Balanced Scorecard mapping
        self.analysis_result.balanced_scorecard = self._map_balanced_scorecard(feature)

        # Critical Value Drivers
        self.analysis_result.critical_value_drivers = self._identify_value_drivers()

        # Strategic Risks
        self.analysis_result.strategic_risks = self._identify_strategic_risks(feature)

    def _map_balanced_scorecard(self, feature: FeatureSpecification) -> BalancedScorecardImpact:
        """Map feature to Balanced Scorecard perspectives."""
        impact = self.analysis_result.impact_level

        return BalancedScorecardImpact(
            financial_impact="Revenue protection/growth through improved product value",
            financial_impact_level=impact,
            customer_impact=f"Enhanced experience for {feature.target_users or 'target users'}",
            customer_impact_level=impact,
            internal_process_impact="Process efficiency through enhanced capabilities",
            internal_process_impact_level=ImpactLevel.MODERATE,
            learning_growth_impact="Team capability building through implementation",
            learning_growth_impact_level=ImpactLevel.MODERATE
        )

    def _identify_value_drivers(self) -> list:
        """Identify critical value drivers."""
        drivers = []

        if self.analysis_result.kano.category == KanoCategory.BASIC:
            drivers.append("Customer Retention: Prevents churn from missing essential capability")

        if self.analysis_result.vrio.rare:
            drivers.append("Differentiation: Provides competitive distinction in market")

        if self.analysis_result.kano.category == KanoCategory.DELIGHTER:
            drivers.append("Customer Delight: Creates positive surprise and advocacy")

        drivers.append("Platform Value: Increases overall product attractiveness")

        return drivers

    def _identify_strategic_risks(self, feature: FeatureSpecification) -> list:
        """Identify strategic risks."""
        risks = []

        risks.append(StrategicRisk(
            risk="Implementation complexity exceeds estimates",
            likelihood="Medium",
            impact="Medium",
            mitigation="Detailed technical spike and phased delivery"
        ))

        if feature.dependencies:
            risks.append(StrategicRisk(
                risk=f"Dependency risks: {', '.join(feature.dependencies[:3])}",
                likelihood="Medium",
                impact="High",
                mitigation="Early integration testing and fallback planning"
            ))

        risks.append(StrategicRisk(
            risk="User adoption below expectations",
            likelihood="Medium",
            impact="Medium",
            mitigation="User research validation and iterative rollout"
        ))

        return risks

    def _generate_recommendations(self):
        """Generate final recommendations."""
        result = self.analysis_result

        # Prioritization decision
        high_impact = result.impact_level in [ImpactLevel.CRITICAL, ImpactLevel.HIGH]
        reasonable_effort = result.effort_level in [EffortLevel.LOW, EffortLevel.MEDIUM]
        strong_vrio = result.vrio.valuable and result.vrio.rare

        result.should_prioritize = (high_impact and reasonable_effort) or (result.kano.category == KanoCategory.BASIC)

        if result.should_prioritize:
            if result.kano.category == KanoCategory.BASIC:
                result.prioritization_rationale = "RECOMMEND: Basic/Must-Have feature essential for customer satisfaction"
            elif strong_vrio:
                result.prioritization_rationale = "RECOMMEND: High-value feature with competitive differentiation potential"
            else:
                result.prioritization_rationale = "RECOMMEND: Favorable impact-to-effort ratio supports prioritization"
        else:
            result.prioritization_rationale = "CONSIDER: Further analysis needed to validate assumptions before commitment"

        # Next steps
        result.next_steps = [
            "Validate assumptions with stakeholder interviews",
            "Conduct user research to confirm problem-solution fit",
            "Perform technical spike to refine effort estimates",
            "Define detailed success metrics and measurement approach",
            "Create implementation roadmap with milestones"
        ]

        # Document assumptions
        result.assumptions = [
            "Feature addresses a validated user need",
            "Technical implementation is feasible within current architecture",
            "Resources can be allocated for development",
            "No major regulatory or compliance blockers exist"
        ]

    # =========================================================================
    # ENHANCED ANALYSIS METHODS (Wishlist Features)
    # =========================================================================

    def analyze_competitive_landscape(self, competitors: list = None,
                                       industry_context: str = "") -> CompetitiveAnalysis:
        """
        Perform Porter's Five Forces competitive analysis.

        Args:
            competitors: List of competitor names/descriptions
            industry_context: Additional industry context for analysis

        Returns:
            CompetitiveAnalysis with Five Forces assessment
        """
        feature = self.analysis_result.feature if self.analysis_result else None
        description_lower = (feature.description.lower() if feature else "") + industry_context.lower()

        analysis = CompetitiveAnalysis()

        # Threat of New Entrants
        high_barrier_indicators = ['patent', 'proprietary', 'exclusive', 'regulated', 'capital intensive']
        low_barrier_indicators = ['saas', 'cloud', 'open source', 'commodity']

        if any(kw in description_lower for kw in high_barrier_indicators):
            intensity = "Low"
            desc = "High barriers to entry protect incumbents"
        elif any(kw in description_lower for kw in low_barrier_indicators):
            intensity = "High"
            desc = "Low barriers allow new competitors to enter easily"
        else:
            intensity = "Medium"
            desc = "Moderate barriers exist but determined competitors can enter"

        analysis.threat_of_new_entrants = CompetitiveForce(
            force="Threat of New Entrants",
            intensity=intensity,
            description=desc,
            key_factors=["Capital requirements", "Brand loyalty", "Regulatory barriers", "Technology expertise"],
            strategic_implications="Monitor emerging competitors and strengthen differentiation"
        )

        # Bargaining Power of Suppliers
        supplier_power_high = ['single source', 'proprietary', 'specialized', 'scarce']
        supplier_power_low = ['commodity', 'multiple vendors', 'standard', 'open source']

        if any(kw in description_lower for kw in supplier_power_high):
            intensity = "High"
            desc = "Limited supplier options increase dependency"
        elif any(kw in description_lower for kw in supplier_power_low):
            intensity = "Low"
            desc = "Multiple supplier options reduce dependency"
        else:
            intensity = "Medium"
            desc = "Balanced supplier relationships"

        analysis.bargaining_power_suppliers = CompetitiveForce(
            force="Bargaining Power of Suppliers",
            intensity=intensity,
            description=desc,
            key_factors=["Supplier concentration", "Switching costs", "Input differentiation"],
            strategic_implications="Diversify supplier base and develop alternatives"
        )

        # Bargaining Power of Buyers
        buyer_power_high = ['enterprise', 'b2b', 'large customer', 'price sensitive']
        buyer_power_low = ['consumer', 'fragmented', 'sticky', 'switching cost']

        if any(kw in description_lower for kw in buyer_power_high):
            intensity = "High"
            desc = "Buyers have significant negotiating leverage"
        elif any(kw in description_lower for kw in buyer_power_low):
            intensity = "Low"
            desc = "Fragmented buyer base with limited individual power"
        else:
            intensity = "Medium"
            desc = "Balanced buyer-seller dynamics"

        analysis.bargaining_power_buyers = CompetitiveForce(
            force="Bargaining Power of Buyers",
            intensity=intensity,
            description=desc,
            key_factors=["Buyer concentration", "Switching costs", "Price sensitivity", "Information availability"],
            strategic_implications="Increase switching costs and demonstrate unique value"
        )

        # Threat of Substitutes
        substitute_high = ['alternative', 'manual process', 'legacy', 'workaround']
        substitute_low = ['unique', 'no alternative', 'essential', 'integrated']

        if any(kw in description_lower for kw in substitute_high):
            intensity = "High"
            desc = "Multiple alternatives or workarounds available"
        elif any(kw in description_lower for kw in substitute_low):
            intensity = "Low"
            desc = "Few viable substitutes exist"
        else:
            intensity = "Medium"
            desc = "Some substitutes available but with trade-offs"

        analysis.threat_of_substitutes = CompetitiveForce(
            force="Threat of Substitutes",
            intensity=intensity,
            description=desc,
            key_factors=["Substitute availability", "Relative price-performance", "Switching costs"],
            strategic_implications="Continuously improve value proposition to outpace substitutes"
        )

        # Competitive Rivalry
        rivalry_high = ['crowded', 'competitive', 'mature market', 'price war']
        rivalry_low = ['niche', 'emerging', 'blue ocean', 'unique']

        if any(kw in description_lower for kw in rivalry_high):
            intensity = "High"
            desc = "Intense competition with established players"
        elif any(kw in description_lower for kw in rivalry_low):
            intensity = "Low"
            desc = "Limited direct competition in the space"
        else:
            intensity = "Medium"
            desc = "Moderate competitive intensity"

        analysis.competitive_rivalry = CompetitiveForce(
            force="Competitive Rivalry",
            intensity=intensity,
            description=desc,
            key_factors=["Number of competitors", "Industry growth rate", "Product differentiation", "Exit barriers"],
            strategic_implications="Focus on differentiation and customer loyalty"
        )

        # Competitors and positioning
        analysis.competitors = competitors or []

        if self.analysis_result and self.analysis_result.vrio:
            if self.analysis_result.vrio.rare:
                analysis.competitive_advantages.append("Unique capabilities not easily replicated")
            if self.analysis_result.vrio.inimitable:
                analysis.competitive_advantages.append("Protected intellectual property or processes")
            if self.analysis_result.vrio.valuable:
                analysis.competitive_advantages.append("Addresses validated customer needs")

        analysis.competitive_disadvantages = [
            "Resource constraints may limit execution speed",
            "Established competitors have brand recognition"
        ]

        analysis.differentiation_strategy = "Focus on unique value proposition and customer experience"

        # Overall assessment
        intensities = [
            analysis.threat_of_new_entrants.intensity,
            analysis.bargaining_power_suppliers.intensity,
            analysis.bargaining_power_buyers.intensity,
            analysis.threat_of_substitutes.intensity,
            analysis.competitive_rivalry.intensity
        ]
        high_count = intensities.count("High")
        low_count = intensities.count("Low")

        if high_count >= 3:
            analysis.industry_attractiveness = "Low"
            analysis.strategic_position = "Challenging environment requiring strong differentiation"
        elif low_count >= 3:
            analysis.industry_attractiveness = "High"
            analysis.strategic_position = "Favorable environment for growth and profitability"
        else:
            analysis.industry_attractiveness = "Medium"
            analysis.strategic_position = "Balanced environment with opportunities and challenges"

        analysis.recommendations = [
            "Build sustainable competitive advantages",
            "Monitor competitor movements and market changes",
            "Invest in customer relationships and switching costs",
            "Continuously innovate to stay ahead of substitutes"
        ]

        # Store in result
        if self.analysis_result:
            self.analysis_result.competitive_analysis = analysis

        return analysis

    def calculate_market_sizing(self, tam: float = 0, sam_percentage: float = 0,
                                 som_percentage: float = 0, growth_rate: float = 0,
                                 unit: str = "USD", methodology: str = "") -> MarketSizing:
        """
        Calculate TAM/SAM/SOM market sizing.

        Args:
            tam: Total Addressable Market value
            sam_percentage: SAM as percentage of TAM (0-100)
            som_percentage: SOM as percentage of SAM (0-100)
            growth_rate: Annual market growth rate (0-100)
            unit: Currency unit
            methodology: Description of sizing methodology

        Returns:
            MarketSizing with calculated values and projections
        """
        sizing = MarketSizing()
        sizing.tam_unit = unit

        # TAM
        sizing.tam_value = tam
        sizing.tam_description = "Total market demand for the product/service category"
        sizing.tam_methodology = methodology or "Top-down market research estimate"

        # SAM
        sizing.sam_percentage_of_tam = sam_percentage
        sizing.sam_value = tam * (sam_percentage / 100) if tam and sam_percentage else 0
        sizing.sam_description = "Market segment reachable with current business model"
        sizing.sam_constraints = [
            "Geographic limitations",
            "Target customer segment focus",
            "Current product capabilities"
        ]

        # SOM
        sizing.som_percentage_of_sam = som_percentage
        sizing.som_value = sizing.sam_value * (som_percentage / 100) if sizing.sam_value and som_percentage else 0
        sizing.som_description = "Realistic market capture based on resources and competition"
        sizing.som_timeline = "3-5 year projection"

        # Growth
        sizing.market_growth_rate = growth_rate
        sizing.growth_drivers = [
            "Digital transformation trends",
            "Increasing market adoption",
            "Expanding use cases"
        ]
        sizing.growth_inhibitors = [
            "Economic uncertainty",
            "Competitive pressure",
            "Regulatory changes"
        ]

        # Revenue projections based on SOM
        if sizing.som_value > 0:
            # Conservative ramp-up: 10% year 1, 30% year 3, 50% year 5
            sizing.revenue_year_1 = sizing.som_value * 0.10
            sizing.revenue_year_3 = sizing.som_value * 0.30 * ((1 + growth_rate/100) ** 2)
            sizing.revenue_year_5 = sizing.som_value * 0.50 * ((1 + growth_rate/100) ** 4)

        sizing.assumptions = [
            f"Market grows at {growth_rate}% annually",
            f"SAM represents {sam_percentage}% of TAM based on segment focus",
            f"SOM capture of {som_percentage}% achievable with planned resources",
            "Revenue ramp: 10% Y1, 30% Y3, 50% Y5 of SOM"
        ]

        # Store in result
        if self.analysis_result:
            self.analysis_result.market_sizing = sizing

        return sizing

    def calculate_priority_matrix(self, impact_score: float = 0, effort_score: float = 0,
                                   alternatives: list = None) -> PriorityMatrix:
        """
        Calculate position on Impact vs Effort priority matrix.

        Args:
            impact_score: Impact score (1-10)
            effort_score: Effort score (1-10)
            alternatives: List of alternative options with their scores

        Returns:
            PriorityMatrix with quadrant positioning and recommendations
        """
        matrix = PriorityMatrix()

        # Use provided scores or derive from existing analysis
        if impact_score > 0:
            matrix.impact_score = min(10, max(1, impact_score))
        elif self.analysis_result:
            # Derive from impact level
            impact_mapping = {
                ImpactLevel.CRITICAL: 10,
                ImpactLevel.HIGH: 8,
                ImpactLevel.MODERATE: 5,
                ImpactLevel.LOW: 3,
                ImpactLevel.MINOR: 1
            }
            matrix.impact_score = impact_mapping.get(self.analysis_result.impact_level, 5)
        else:
            matrix.impact_score = 5

        if effort_score > 0:
            matrix.effort_score = min(10, max(1, effort_score))
        elif self.analysis_result:
            # Derive from effort level
            effort_mapping = {
                EffortLevel.HIGH: 8,
                EffortLevel.MEDIUM: 5,
                EffortLevel.LOW: 2
            }
            matrix.effort_score = effort_mapping.get(self.analysis_result.effort_level, 5)
        else:
            matrix.effort_score = 5

        # Determine quadrant
        matrix.determine_quadrant()

        # Position rationale
        quadrant_rationales = {
            "Quick Wins (High Impact, Low Effort)":
                "High-priority item that delivers significant value with minimal investment",
            "Major Projects (High Impact, High Effort)":
                "Strategic initiative requiring significant resources but delivering substantial value",
            "Fill-Ins (Low Impact, Low Effort)":
                "Nice-to-have that can be done when resources are available",
            "Thankless Tasks (Low Impact, High Effort)":
                "Consider deprioritizing or finding more efficient alternatives"
        }
        matrix.position_rationale = quadrant_rationales.get(matrix.quadrant, "")

        # Alternatives comparison
        matrix.alternatives = alternatives or []

        # Action recommendation based on quadrant
        action_recommendations = {
            "Quick Wins (High Impact, Low Effort)":
                "DO NOW: Implement immediately to capture quick value",
            "Major Projects (High Impact, High Effort)":
                "PLAN: Schedule for dedicated sprint with proper resources",
            "Fill-Ins (Low Impact, Low Effort)":
                "CONSIDER: Add to backlog for opportunistic completion",
            "Thankless Tasks (Low Impact, High Effort)":
                "AVOID: Deprioritize or find alternative approaches"
        }
        matrix.action_recommendation = action_recommendations.get(matrix.quadrant, "Evaluate further")

        # Priority rank (1 = highest)
        priority_ranks = {
            "Quick Wins (High Impact, Low Effort)": 1,
            "Major Projects (High Impact, High Effort)": 2,
            "Fill-Ins (Low Impact, Low Effort)": 3,
            "Thankless Tasks (Low Impact, High Effort)": 4
        }
        matrix.priority_rank = priority_ranks.get(matrix.quadrant, 3)

        # Store in result
        if self.analysis_result:
            self.analysis_result.priority_matrix = matrix

        return matrix

    def run_enhanced_analysis(self, competitors: list = None, tam: float = 0,
                               sam_percentage: float = 0, som_percentage: float = 0,
                               growth_rate: float = 0, impact_score: float = 0,
                               effort_score: float = 0) -> AnalysisResult:
        """
        Run all enhanced analyses (competitive, market sizing, priority matrix).

        This method should be called after the base analyze() method.
        """
        if not self.analysis_result:
            raise ValueError("Run analyze() first before enhanced analysis")

        self.analyze_competitive_landscape(competitors=competitors)
        self.calculate_market_sizing(
            tam=tam, sam_percentage=sam_percentage,
            som_percentage=som_percentage, growth_rate=growth_rate
        )
        self.calculate_priority_matrix(
            impact_score=impact_score, effort_score=effort_score
        )

        return self.analysis_result

    # =========================================================================
    # EXPORT METHODS
    # =========================================================================

    def export_to_json(self, filepath: str = None) -> str:
        """
        Export analysis result to JSON format.

        Args:
            filepath: Optional filepath to save JSON (if None, returns string)

        Returns:
            JSON string representation of the analysis
        """
        if not self.analysis_result:
            raise ValueError("No analysis result to export. Run analyze() first.")

        def serialize(obj):
            """Custom serializer for dataclasses and enums."""
            if hasattr(obj, '__dataclass_fields__'):
                return {k: serialize(v) for k, v in obj.__dict__.items()}
            elif isinstance(obj, Enum):
                return obj.value
            elif isinstance(obj, list):
                return [serialize(item) for item in obj]
            elif isinstance(obj, dict):
                return {k: serialize(v) for k, v in obj.items()}
            else:
                return obj

        data = serialize(self.analysis_result)
        json_str = json.dumps(data, indent=2, default=str)

        if filepath:
            with open(filepath, 'w') as f:
                f.write(json_str)
            print(f"JSON exported to: {filepath}")

        return json_str

    def export_to_csv(self, filepath: str = None) -> str:
        """
        Export analysis summary to CSV format.

        Args:
            filepath: Optional filepath to save CSV (if None, returns string)

        Returns:
            CSV string representation of the analysis summary
        """
        if not self.analysis_result:
            raise ValueError("No analysis result to export. Run analyze() first.")

        result = self.analysis_result

        # Build CSV rows
        rows = []
        rows.append(["Section", "Field", "Value"])

        # Feature info
        rows.append(["Feature", "Name", result.feature.name])
        rows.append(["Feature", "Description", result.feature.description])
        rows.append(["Feature", "Target Users", result.feature.target_users])
        rows.append(["Feature", "Problem Statement", result.feature.problem_statement])

        # Analysis timestamp
        rows.append(["Analysis", "Timestamp", result.timestamp])

        # JTBD
        rows.append(["JTBD", "Functional Job", result.jtbd.functional_job])
        rows.append(["JTBD", "Emotional Job", result.jtbd.emotional_job])
        rows.append(["JTBD", "Social Job", result.jtbd.social_job])

        # Kano
        rows.append(["Kano", "Category", result.kano.category.value])
        rows.append(["Kano", "Rationale", result.kano.rationale])

        # VRIO
        rows.append(["VRIO", "Valuable", "Yes" if result.vrio.valuable else "No"])
        rows.append(["VRIO", "Rare", "Yes" if result.vrio.rare else "No"])
        rows.append(["VRIO", "Inimitable", "Yes" if result.vrio.inimitable else "No"])
        rows.append(["VRIO", "Organized", "Yes" if result.vrio.organized else "No"])
        rows.append(["VRIO", "Competitive Implication", result.vrio.competitive_implication])

        # Prioritization
        rows.append(["Prioritization", "Impact Level", result.impact_level.value])
        rows.append(["Prioritization", "Effort Level", result.effort_level.value])
        rows.append(["Prioritization", "RICE Score", str(result.rice.score)])
        rows.append(["Prioritization", "Should Prioritize", "Yes" if result.should_prioritize else "No"])

        # Enhanced Analysis (if available)
        if result.competitive_analysis:
            ca = result.competitive_analysis
            rows.append(["Competitive", "Industry Attractiveness", ca.industry_attractiveness])
            rows.append(["Competitive", "New Entrants Threat", ca.threat_of_new_entrants.intensity])
            rows.append(["Competitive", "Supplier Power", ca.bargaining_power_suppliers.intensity])
            rows.append(["Competitive", "Buyer Power", ca.bargaining_power_buyers.intensity])
            rows.append(["Competitive", "Substitutes Threat", ca.threat_of_substitutes.intensity])
            rows.append(["Competitive", "Rivalry Intensity", ca.competitive_rivalry.intensity])

        if result.market_sizing:
            ms = result.market_sizing
            rows.append(["Market Sizing", "TAM", ms.format_currency(ms.tam_value)])
            rows.append(["Market Sizing", "SAM", ms.format_currency(ms.sam_value)])
            rows.append(["Market Sizing", "SOM", ms.format_currency(ms.som_value)])
            rows.append(["Market Sizing", "Growth Rate", f"{ms.market_growth_rate}%"])
            rows.append(["Market Sizing", "Revenue Y1", ms.format_currency(ms.revenue_year_1)])
            rows.append(["Market Sizing", "Revenue Y3", ms.format_currency(ms.revenue_year_3)])
            rows.append(["Market Sizing", "Revenue Y5", ms.format_currency(ms.revenue_year_5)])

        if result.priority_matrix:
            pm = result.priority_matrix
            rows.append(["Priority Matrix", "Impact Score", str(pm.impact_score)])
            rows.append(["Priority Matrix", "Effort Score", str(pm.effort_score)])
            rows.append(["Priority Matrix", "Quadrant", pm.quadrant])
            rows.append(["Priority Matrix", "Priority Rank", str(pm.priority_rank)])
            rows.append(["Priority Matrix", "Recommendation", pm.action_recommendation])

        # Convert to CSV string
        import csv
        import io

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerows(rows)
        csv_str = output.getvalue()

        if filepath:
            with open(filepath, 'w', newline='') as f:
                f.write(csv_str)
            print(f"CSV exported to: {filepath}")

        return csv_str


# =============================================================================
# REPORT GENERATOR
# =============================================================================

class ReportGenerator:
    """Generates markdown reports from analysis results."""

    @staticmethod
    def generate(result: AnalysisResult) -> str:
        """Generate complete markdown report."""
        sections = [
            ReportGenerator._header(result),
            ReportGenerator._feature_overview(result),
            ReportGenerator._context_mapping(result),
            ReportGenerator._value_chain_mapping(result),
            ReportGenerator._strategic_analysis(result),
            ReportGenerator._prioritization(result),
            ReportGenerator._strategic_impact(result),
        ]

        # Add enhanced analysis sections if available
        if result.competitive_analysis:
            sections.append(ReportGenerator._competitive_analysis(result))
        if result.market_sizing:
            sections.append(ReportGenerator._market_sizing(result))
        if result.priority_matrix:
            sections.append(ReportGenerator._priority_matrix(result))

        sections.extend([
            ReportGenerator._recommendation_summary(result),
            ReportGenerator._footer(result)
        ])
        return "\n".join(sections)

    @staticmethod
    def _header(result: AnalysisResult) -> str:
        return f"""# Feature-to-Value-Chain Report

**Feature:** {result.feature.name}
**Analysis Date:** {result.timestamp}
**Industry:** {result.feature.industry or 'Not specified'}
**Company Stage:** {result.feature.company_stage or 'Not specified'}

---
"""

    @staticmethod
    def _feature_overview(result: AnalysisResult) -> str:
        return f"""## 1. Feature Overview

### Summary
{result.feature.description}

**Problem Statement:** {result.feature.problem_statement or 'Not specified'}
**Proposed Solution:** {result.feature.proposed_solution or 'Not specified'}
**Target Users:** {result.feature.target_users or 'Not specified'}

### Jobs To Be Done (JTBD)
*Framework: Clayton Christensen's Jobs Theory*

- **Functional Job:** {result.jtbd.functional_job}
- **Emotional Job:** {result.jtbd.emotional_job}
- **Social Job:** {result.jtbd.social_job}
- **Job Statement:** "{result.jtbd.job_statement}"

### Kano Categorization
*Framework: Noriaki Kano's Model of Customer Satisfaction*

- **Category:** {result.kano.category.value}
- **Rationale:** {result.kano.rationale}
- **Customer Expectation:** {result.kano.customer_expectation_level}

---
"""

    @staticmethod
    def _context_mapping(result: AnalysisResult) -> str:
        bmc = result.business_model_canvas
        deps = ", ".join(result.ecosystem_dependencies) if result.ecosystem_dependencies else "None identified"

        return f"""## 2. Context Mapping

### Business Model Impact
*Framework: Alexander Osterwalder's Business Model Canvas*

| Component | Impact |
|-----------|--------|
| Value Proposition | {bmc.value_proposition} |
| Customer Segments | {bmc.customer_segments} |
| Customer Relationships | {bmc.customer_relationships} |
| Channels | {bmc.channels} |
| Revenue Streams | {bmc.revenue_streams} |
| Key Activities | {bmc.key_activities} |
| Key Resources | {bmc.key_resources} |
| Key Partnerships | {bmc.key_partnerships} |
| Cost Structure | {bmc.cost_structure} |

### Ecosystem Dependencies
{deps}

---
"""

    @staticmethod
    def _value_chain_mapping(result: AnalysisResult) -> str:
        vc = result.value_chain

        primary = []
        if vc.inbound_logistics: primary.append(f"- **Inbound Logistics:** {vc.inbound_logistics}")
        if vc.operations: primary.append(f"- **Operations:** {vc.operations}")
        if vc.outbound_logistics: primary.append(f"- **Outbound Logistics:** {vc.outbound_logistics}")
        if vc.marketing_sales: primary.append(f"- **Marketing & Sales:** {vc.marketing_sales}")
        if vc.service: primary.append(f"- **Service:** {vc.service}")

        support = []
        if vc.firm_infrastructure: support.append(f"- **Firm Infrastructure:** {vc.firm_infrastructure}")
        if vc.human_resource_management: support.append(f"- **HR Management:** {vc.human_resource_management}")
        if vc.technology_development: support.append(f"- **Technology Development:** {vc.technology_development}")
        if vc.procurement: support.append(f"- **Procurement:** {vc.procurement}")

        primary_text = "\n".join(primary) if primary else "- No direct primary activity impact identified"
        support_text = "\n".join(support) if support else "- No direct support activity impact identified"

        return f"""## 3. Value Chain Mapping

### Primary Activity Impact
*Framework: Michael Porter's Value Chain*

{primary_text}

### Support Activity Impact
{support_text}

### Wardley Map Positioning
*Framework: Simon Wardley's Mapping*

- **Evolution Stage:** {vc.wardley_evolution.value}
- **Visibility:** {vc.wardley_visibility}

---
"""

    @staticmethod
    def _strategic_analysis(result: AnalysisResult) -> str:
        vrio = result.vrio
        swot = result.swot
        pestel = result.pestel

        vrio_table = f"""| Criterion | Assessment | Rationale |
|-----------|------------|-----------|
| Valuable | {'Yes' if vrio.valuable else 'No'} | {vrio.valuable_rationale} |
| Rare | {'Yes' if vrio.rare else 'No'} | {vrio.rare_rationale} |
| Inimitable | {'Yes' if vrio.inimitable else 'No'} | {vrio.inimitable_rationale} |
| Organized | {'Yes' if vrio.organized else 'No'} | {vrio.organized_rationale} |

**Competitive Implication:** {vrio.competitive_implication}"""

        strengths = "\n".join([f"- {s}" for s in swot.strengths])
        weaknesses = "\n".join([f"- {w}" for w in swot.weaknesses])
        opportunities = "\n".join([f"- {o}" for o in swot.opportunities])
        threats = "\n".join([f"- {t}" for t in swot.threats])

        bcg_text = f"**BCG Matrix Placement:** {result.bcg_quadrant.value}" if result.bcg_quadrant else ""

        return f"""## 4. Strategic Analysis

### VRIO Analysis
*Framework: Jay Barney's Resource-Based View*

{vrio_table}

### SWOT Analysis
*Framework: Albert Humphrey's SWOT*

**Strengths:**
{strengths}

**Weaknesses:**
{weaknesses}

**Opportunities:**
{opportunities}

**Threats:**
{threats}

### PESTEL Analysis
*Framework: Francis Aguilar's PEST (extended)*

| Factor | Assessment |
|--------|------------|
| Political | {pestel.political} |
| Economic | {pestel.economic} |
| Social | {pestel.social} |
| Technological | {pestel.technological} |
| Environmental | {pestel.environmental} |
| Legal | {pestel.legal} |

{bcg_text}

---
"""

    @staticmethod
    def _prioritization(result: AnalysisResult) -> str:
        rice = result.rice
        cb = result.cost_benefit

        costs = "\n".join([f"- {c}" for c in cb.costs])
        benefits = "\n".join([f"- {b}" for b in cb.benefits])

        return f"""## 5. Prioritization

### Impact/Effort Matrix Placement
- **Impact Level:** {result.impact_level.value}
- **Effort Level:** {result.effort_level.value}
- **Matrix Position:** {result.impact_level.value} Impact / {result.effort_level.value} Effort

### Cost-Benefit Summary
**Costs:**
{costs}

**Benefits:**
{benefits}

- **Net Benefit (Qualitative):** {cb.net_benefit_qualitative}
- **Payback Period:** {cb.payback_period_estimate}
- **ROI Estimate:** {cb.roi_estimate}

### RICE Scoring
*Framework: Intercom's RICE Prioritization*

| Component | Value | Notes |
|-----------|-------|-------|
| Reach | {rice.reach} | Users/transactions per quarter |
| Impact | {rice.impact} | Scale: 0.25-3.0 |
| Confidence | {rice.confidence:.0%} | Based on available data |
| Effort | {rice.effort} | Person-months |
| **RICE Score** | **{rice.score:.1f}** | Higher = Higher Priority |

---
"""

    @staticmethod
    def _strategic_impact(result: AnalysisResult) -> str:
        bsc = result.balanced_scorecard
        drivers = "\n".join([f"- {d}" for d in result.critical_value_drivers])

        risks_rows = []
        for risk in result.strategic_risks:
            if isinstance(risk, StrategicRisk):
                risks_rows.append(f"| {risk.risk} | {risk.likelihood} | {risk.impact} | {risk.mitigation} |")
        risks_table = "\n".join(risks_rows)

        return f"""## 6. Strategic Impact

### Balanced Scorecard Mapping
*Framework: Kaplan & Norton's Balanced Scorecard*

| Perspective | Impact | Level |
|-------------|--------|-------|
| Financial | {bsc.financial_impact} | {bsc.financial_impact_level.value} |
| Customer | {bsc.customer_impact} | {bsc.customer_impact_level.value} |
| Internal Process | {bsc.internal_process_impact} | {bsc.internal_process_impact_level.value} |
| Learning & Growth | {bsc.learning_growth_impact} | {bsc.learning_growth_impact_level.value} |

### Critical Value Drivers
{drivers}

### Strategic Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
{risks_table}

---
"""

    @staticmethod
    def _competitive_analysis(result: AnalysisResult) -> str:
        """Generate competitive analysis section (Porter's Five Forces)."""
        ca = result.competitive_analysis
        if not ca:
            return ""

        # Five Forces table
        forces_rows = []
        for force in [ca.threat_of_new_entrants, ca.bargaining_power_suppliers,
                      ca.bargaining_power_buyers, ca.threat_of_substitutes,
                      ca.competitive_rivalry]:
            if force:
                forces_rows.append(f"| {force.force} | {force.intensity} | {force.description} |")
        forces_table = "\n".join(forces_rows)

        # Key factors for each force
        key_factors_text = ""
        for force in [ca.threat_of_new_entrants, ca.bargaining_power_suppliers,
                      ca.bargaining_power_buyers, ca.threat_of_substitutes,
                      ca.competitive_rivalry]:
            if force and force.key_factors:
                factors = ", ".join(force.key_factors)
                key_factors_text += f"- **{force.force}:** {factors}\n"

        # Competitive advantages/disadvantages
        advantages = "\n".join([f"- {a}" for a in ca.competitive_advantages]) if ca.competitive_advantages else "- To be identified"
        disadvantages = "\n".join([f"- {d}" for d in ca.competitive_disadvantages]) if ca.competitive_disadvantages else "- To be identified"

        # Competitors
        competitors_text = ", ".join(ca.competitors) if ca.competitors else "Not specified"

        # Recommendations
        recommendations = "\n".join([f"- {r}" for r in ca.recommendations]) if ca.recommendations else "- Conduct detailed competitive analysis"

        return f"""## 7. Competitive Analysis

### Porter's Five Forces
*Framework: Michael Porter's Five Forces Model*

| Force | Intensity | Description |
|-------|-----------|-------------|
{forces_table}

### Key Factors by Force
{key_factors_text}

### Competitive Positioning

**Industry Attractiveness:** {ca.industry_attractiveness}

**Strategic Position:** {ca.strategic_position}

**Known Competitors:** {competitors_text}

**Competitive Advantages:**
{advantages}

**Competitive Disadvantages:**
{disadvantages}

**Differentiation Strategy:** {ca.differentiation_strategy}

### Strategic Recommendations
{recommendations}

---
"""

    @staticmethod
    def _market_sizing(result: AnalysisResult) -> str:
        """Generate market sizing section (TAM/SAM/SOM)."""
        ms = result.market_sizing
        if not ms:
            return ""

        # Growth drivers and inhibitors
        drivers = "\n".join([f"- {d}" for d in ms.growth_drivers]) if ms.growth_drivers else "- To be identified"
        inhibitors = "\n".join([f"- {i}" for i in ms.growth_inhibitors]) if ms.growth_inhibitors else "- To be identified"

        # SAM constraints
        constraints = "\n".join([f"- {c}" for c in ms.sam_constraints]) if ms.sam_constraints else "- To be defined"

        # Assumptions
        assumptions = "\n".join([f"- {a}" for a in ms.assumptions]) if ms.assumptions else "- To be validated"

        return f"""## 8. Market Sizing

### TAM/SAM/SOM Analysis
*Framework: Market Sizing Funnel*

```
TAM (Total Addressable Market)
├── {ms.format_currency(ms.tam_value)}
│   └── {ms.tam_description}
│
├── SAM (Serviceable Addressable Market)
│   ├── {ms.format_currency(ms.sam_value)} ({ms.sam_percentage_of_tam}% of TAM)
│   └── {ms.sam_description}
│
└── SOM (Serviceable Obtainable Market)
    ├── {ms.format_currency(ms.som_value)} ({ms.som_percentage_of_sam}% of SAM)
    └── {ms.som_description}
```

### Market Metrics

| Metric | Value |
|--------|-------|
| TAM | {ms.format_currency(ms.tam_value)} |
| SAM | {ms.format_currency(ms.sam_value)} |
| SOM | {ms.format_currency(ms.som_value)} |
| Market Growth Rate | {ms.market_growth_rate}% annually |
| Timeline | {ms.som_timeline} |

### SAM Constraints
{constraints}

### Revenue Projections

| Year | Projected Revenue |
|------|-------------------|
| Year 1 | {ms.format_currency(ms.revenue_year_1)} |
| Year 3 | {ms.format_currency(ms.revenue_year_3)} |
| Year 5 | {ms.format_currency(ms.revenue_year_5)} |

### Growth Drivers
{drivers}

### Growth Inhibitors
{inhibitors}

### Key Assumptions
{assumptions}

### Methodology
{ms.tam_methodology}

---
"""

    @staticmethod
    def _priority_matrix(result: AnalysisResult) -> str:
        """Generate priority matrix section (Impact vs Effort)."""
        pm = result.priority_matrix
        if not pm:
            return ""

        # ASCII visualization of the matrix
        matrix_visual = """```
              HIGH IMPACT
                   │
     Major         │         Quick
    Projects       │          Wins
    (Plan)         │       (Do Now)
                   │
───────────────────┼───────────────────
                   │
   Thankless       │        Fill-Ins
     Tasks         │       (Consider)
    (Avoid)        │
                   │
              LOW IMPACT

    HIGH EFFORT ◄──┼──► LOW EFFORT
```"""

        # Position marker based on scores
        position = f"Impact: {pm.impact_score}/10, Effort: {pm.effort_score}/10"

        # Alternatives comparison if available
        alternatives_text = ""
        if pm.alternatives:
            alt_rows = []
            for alt in pm.alternatives:
                if isinstance(alt, dict):
                    alt_rows.append(f"| {alt.get('name', 'N/A')} | {alt.get('impact', 'N/A')} | {alt.get('effort', 'N/A')} |")
            if alt_rows:
                alternatives_text = f"""
### Alternatives Comparison

| Alternative | Impact | Effort |
|-------------|--------|--------|
{chr(10).join(alt_rows)}
"""

        return f"""## 9. Priority Matrix

### Impact vs Effort Positioning
*Framework: Eisenhower Matrix / Value-Effort Matrix*

{matrix_visual}

### Current Position

**Quadrant:** {pm.quadrant}

**Scores:** {position}

**Priority Rank:** {pm.priority_rank} (1 = Highest Priority)

**Rationale:** {pm.position_rationale}

### Action Recommendation

{pm.action_recommendation}
{alternatives_text}
---
"""

    @staticmethod
    def _recommendation_summary(result: AnalysisResult) -> str:
        next_steps = "\n".join([f"{i+1}. {step}" for i, step in enumerate(result.next_steps)])
        assumptions = "\n".join([f"- {a}" for a in result.assumptions])

        priority_emoji = "**YES**" if result.should_prioritize else "CONSIDER"

        return f"""## Recommendation Summary

### Should this feature be prioritized?

{priority_emoji}

{result.prioritization_rationale}

### Suggested Next Steps

{next_steps}

### Key Assumptions

{assumptions}

---
"""

    @staticmethod
    def _footer(result: AnalysisResult) -> str:
        frameworks = [
            "Porter's Value Chain", "VRIO", "SWOT", "PESTEL",
            "Kano Model", "Jobs To Be Done", "Business Model Canvas",
            "Balanced Scorecard", "RICE Scoring"
        ]

        # Add enhanced frameworks if used
        if result.competitive_analysis:
            frameworks.append("Porter's Five Forces")
        if result.market_sizing:
            frameworks.append("TAM/SAM/SOM Market Sizing")
        if result.priority_matrix:
            frameworks.append("Impact vs Effort Matrix")

        frameworks_text = ", ".join(frameworks)

        return f"""*This analysis was generated by the Business Analyst Agent using established strategic frameworks including {frameworks_text}.*

*For best results, validate assumptions with stakeholder input and quantitative data.*
"""


# =============================================================================
# CLI INTERFACE
# =============================================================================

def create_sample_feature() -> FeatureSpecification:
    """Create a sample feature for demonstration."""
    return FeatureSpecification(
        name="AI-Powered Document Analysis",
        description="Implement an AI-powered document analysis feature that automatically extracts key insights, entities, and action items from uploaded documents.",
        target_users="Knowledge workers, legal professionals, researchers",
        problem_statement="Users spend hours manually reviewing documents to extract relevant information",
        proposed_solution="Use NLP/ML models to automatically analyze documents and surface key information",
        success_metrics=[
            "80% reduction in document review time",
            "90% accuracy in entity extraction",
            "User satisfaction score > 4.5/5"
        ],
        constraints=[
            "Must comply with data privacy regulations",
            "Processing time < 30 seconds per document",
            "Support for PDF, DOCX, and TXT formats"
        ],
        dependencies=[
            "Cloud ML infrastructure",
            "Document parsing library",
            "Entity recognition model"
        ],
        organization_context="B2B SaaS company providing productivity tools",
        industry="Enterprise Software",
        company_stage="growth"
    )


def interactive_feature_input() -> FeatureSpecification:
    """Interactively collect feature specification from user."""
    print("\n" + "="*60)
    print("BUSINESS ANALYST AGENT - Feature Specification Input")
    print("="*60 + "\n")

    name = input("Feature Name: ").strip()
    description = input("Feature Description: ").strip()
    target_users = input("Target Users: ").strip()
    problem_statement = input("Problem Statement: ").strip()
    proposed_solution = input("Proposed Solution: ").strip()

    print("\nSuccess Metrics (comma-separated, or press Enter to skip):")
    metrics_input = input("> ").strip()
    success_metrics = [m.strip() for m in metrics_input.split(",")] if metrics_input else []

    print("\nConstraints (comma-separated, or press Enter to skip):")
    constraints_input = input("> ").strip()
    constraints = [c.strip() for c in constraints_input.split(",")] if constraints_input else []

    print("\nDependencies (comma-separated, or press Enter to skip):")
    deps_input = input("> ").strip()
    dependencies = [d.strip() for d in deps_input.split(",")] if deps_input else []

    organization_context = input("\nOrganization Context: ").strip()
    industry = input("Industry: ").strip()
    company_stage = input("Company Stage (startup/growth/mature): ").strip()

    return FeatureSpecification(
        name=name or "Unnamed Feature",
        description=description or "No description provided",
        target_users=target_users,
        problem_statement=problem_statement,
        proposed_solution=proposed_solution,
        success_metrics=success_metrics,
        constraints=constraints,
        dependencies=dependencies,
        organization_context=organization_context,
        industry=industry,
        company_stage=company_stage
    )


def main():
    """Main entry point for the Business Analyst Agent."""
    import sys

    print("\n" + "="*60)
    print("       BUSINESS ANALYST AGENT")
    print("       Feature-to-Value-Chain Analysis")
    print("="*60)

    # Parse command line arguments
    args = sys.argv[1:]
    run_enhanced = "--enhanced" in args or "-e" in args
    export_json = "--json" in args
    export_csv = "--csv" in args

    # Check for command line arguments
    if "--demo" in args:
        print("\nRunning demo analysis with sample feature...")
        feature = create_sample_feature()
    elif "--interactive" in args:
        feature = interactive_feature_input()
    elif "--help" in args or "-h" in args:
        print("""
Usage: python business_analyst_agent.py [options]

Options:
    --demo          Run analysis on a sample feature
    --interactive   Input feature details interactively
    --enhanced, -e  Include enhanced analysis (Five Forces, TAM/SAM/SOM, Priority Matrix)
    --json          Export analysis to JSON file
    --csv           Export analysis summary to CSV file
    --help, -h      Show this help message

Examples:
    python business_analyst_agent.py --demo
    python business_analyst_agent.py --demo --enhanced
    python business_analyst_agent.py --demo --enhanced --json --csv
    python business_analyst_agent.py --interactive --enhanced

If no option is provided, runs demo analysis.
        """)
        return
    elif len(args) == 0 or all(a.startswith("-") for a in args):
        print("\nRunning demo analysis (use --interactive for custom input)...")
        feature = create_sample_feature()
    else:
        # Check for unknown options
        known_opts = {"--demo", "--interactive", "--enhanced", "-e", "--json", "--csv", "--help", "-h"}
        unknown = [a for a in args if a.startswith("-") and a not in known_opts]
        if unknown:
            print(f"Unknown option(s): {', '.join(unknown)}")
            print("Use --help for usage information")
            return
        feature = create_sample_feature()

    # Run analysis
    print(f"\nAnalyzing feature: {feature.name}")
    print("-" * 40)

    agent = BusinessAnalystAgent()
    result = agent.analyze(feature)

    # Run enhanced analysis if requested
    if run_enhanced:
        print("Running enhanced analysis (Five Forces, Market Sizing, Priority Matrix)...")
        agent.run_enhanced_analysis(
            competitors=["Competitor A", "Competitor B", "Competitor C"],
            tam=10_000_000_000,  # $10B TAM example
            sam_percentage=15,   # 15% of TAM
            som_percentage=5,    # 5% of SAM
            growth_rate=12       # 12% annual growth
        )

    # Generate report
    report = ReportGenerator.generate(result)

    # Output report
    print("\n" + report)

    # Save report to file
    base_filename = feature.name.lower().replace(' ', '_').replace('-', '_')
    report_filename = f"analysis_report_{base_filename}.md"
    with open(report_filename, 'w') as f:
        f.write(report)
    print(f"\nReport saved to: {report_filename}")

    # Export to JSON if requested
    if export_json:
        json_filename = f"analysis_{base_filename}.json"
        agent.export_to_json(json_filename)

    # Export to CSV if requested
    if export_csv:
        csv_filename = f"analysis_{base_filename}.csv"
        agent.export_to_csv(csv_filename)


if __name__ == "__main__":
    main()
