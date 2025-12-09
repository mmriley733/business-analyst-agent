#!/usr/bin/env python3
"""
JSON-based interface for the Business Analyst Agent.
Allows analyzing features from JSON files for batch processing and integration.
"""

import json
import sys
from pathlib import Path
from business_analyst_agent import (
    BusinessAnalystAgent,
    FeatureSpecification,
    ReportGenerator
)


def load_feature_from_json(json_path: str) -> FeatureSpecification:
    """Load a feature specification from a JSON file."""
    with open(json_path, 'r') as f:
        data = json.load(f)

    return FeatureSpecification(
        name=data.get('name', 'Unnamed Feature'),
        description=data.get('description', ''),
        target_users=data.get('target_users', ''),
        problem_statement=data.get('problem_statement', ''),
        proposed_solution=data.get('proposed_solution', ''),
        success_metrics=data.get('success_metrics', []),
        constraints=data.get('constraints', []),
        dependencies=data.get('dependencies', []),
        organization_context=data.get('organization_context', ''),
        industry=data.get('industry', ''),
        company_stage=data.get('company_stage', '')
    )


def analyze_feature_json(json_path: str, output_path: str = None) -> str:
    """
    Analyze a feature from a JSON file and return the markdown report.

    Args:
        json_path: Path to the JSON feature specification file
        output_path: Optional path to save the markdown report

    Returns:
        The generated markdown report
    """
    # Load feature
    feature = load_feature_from_json(json_path)

    # Run analysis
    agent = BusinessAnalystAgent()
    result = agent.analyze(feature)

    # Generate report
    report = ReportGenerator.generate(result)

    # Save if output path provided
    if output_path:
        with open(output_path, 'w') as f:
            f.write(report)
        print(f"Report saved to: {output_path}")

    return report


def main():
    """CLI entry point for JSON-based analysis."""
    if len(sys.argv) < 2:
        print("""
Usage: python analyze_from_json.py <input.json> [output.md]

Arguments:
    input.json    Path to JSON file containing feature specification
    output.md     Optional path for output markdown report

Example:
    python analyze_from_json.py feature_input.json report.md
        """)
        sys.exit(1)

    json_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None

    if not Path(json_path).exists():
        print(f"Error: File not found: {json_path}")
        sys.exit(1)

    report = analyze_feature_json(json_path, output_path)

    if not output_path:
        print(report)


if __name__ == "__main__":
    main()
