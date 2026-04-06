"""Pipeline optimization service."""

from __future__ import annotations

import json
from typing import Any

from app.utils.llm import structured_completion


def optimize_pipeline(
    parsed_data: dict[str, Any],
    analysis: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate optimization suggestions for a pipeline."""
    optimizations: list[dict[str, Any]] = []

    optimizations.extend(_rule_based_optimizations(parsed_data))

    if analysis and analysis.get("issues"):
        optimizations.extend(_issue_based_optimizations(analysis["issues"]))

    ai_optimizations = _get_ai_optimizations(parsed_data, analysis)
    if ai_optimizations and "optimizations" in ai_optimizations:
        optimizations.extend(ai_optimizations["optimizations"])

    estimated = _estimate_improvement(optimizations)
    cost_analysis = _cost_analysis(parsed_data, optimizations)

    return {
        "pipeline_id": "",
        "optimizations": optimizations,
        "estimated_improvement": estimated,
        "cost_analysis": cost_analysis,
    }


def _rule_based_optimizations(
    parsed_data: dict[str, Any],
) -> list[dict[str, Any]]:
    """Generate rule-based optimization suggestions."""
    optimizations: list[dict[str, Any]] = []
    activities = parsed_data.get("activities", [])
    pipeline_type = parsed_data.get("type", "adf")

    # Parallelization opportunities
    sequential_groups = _find_parallelizable_groups(activities)
    if sequential_groups:
        optimizations.append(
            {
                "category": "parallelization",
                "description": (
                    "Identified activities that can run in parallel"
                ),
                "impact": "high",
                "suggested_change": (
                    f"Remove unnecessary sequential dependencies for: "
                    f"{', '.join(sequential_groups)}"
                ),
                "explanation": (
                    "Running independent activities in parallel can "
                    "significantly reduce total pipeline execution time."
                ),
            }
        )

    # Incremental loading
    copy_activities = [a for a in activities if "Copy" in a.get("type", "")]
    for copy_act in copy_activities:
        type_props = copy_act.get("type_properties", {})
        source = type_props.get("source", {})
        if not source.get("sqlReaderQuery") and not source.get("query"):
            optimizations.append(
                {
                    "category": "incremental_loading",
                    "description": (
                        f"Convert '{copy_act['name']}' to incremental loading"
                    ),
                    "impact": "high",
                    "suggested_change": (
                        "Add a watermark column and WHERE clause to load "
                        "only new/changed data since last run."
                    ),
                    "explanation": (
                        "Full table loads are expensive. Incremental loading "
                        "reduces data volume, costs, and execution time."
                    ),
                }
            )

    # Partition strategy
    if pipeline_type == "synapse":
        for activity in activities:
            if "SqlPool" in activity.get("type", ""):
                optimizations.append(
                    {
                        "category": "partitioning",
                        "description": (
                            f"Review partition strategy for '{activity['name']}'"
                        ),
                        "impact": "medium",
                        "suggested_change": (
                            "Ensure target tables use appropriate distribution "
                            "(hash, round-robin, or replicated) based on query patterns."
                        ),
                        "explanation": (
                            "Proper partitioning in Synapse reduces data movement "
                            "during queries and improves performance."
                        ),
                    }
                )

    # Caching for Lookup activities
    lookup_activities = [
        a for a in activities if "Lookup" in a.get("type", "")
    ]
    if len(lookup_activities) > 2:
        optimizations.append(
            {
                "category": "caching",
                "description": "Cache frequently used lookup results",
                "impact": "medium",
                "suggested_change": (
                    "Store lookup results in pipeline variables and reuse "
                    "them instead of making repeated database calls."
                ),
                "explanation": (
                    "Multiple lookup activities querying the same data can "
                    "be consolidated to reduce database load."
                ),
            }
        )

    return optimizations


def _issue_based_optimizations(
    issues: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Convert analysis issues into optimization suggestions."""
    optimizations: list[dict[str, Any]] = []
    for issue in issues:
        if issue.get("severity") in ("critical", "warning") and issue.get(
            "suggestion"
        ):
            optimizations.append(
                {
                    "category": issue.get("category", "general"),
                    "description": issue["message"],
                    "impact": (
                        "high" if issue["severity"] == "critical" else "medium"
                    ),
                    "suggested_change": issue["suggestion"],
                    "explanation": (
                        f"Addressing this {issue['severity']} issue will "
                        "improve pipeline reliability and performance."
                    ),
                }
            )
    return optimizations


def _find_parallelizable_groups(
    activities: list[dict[str, Any]],
) -> list[str]:
    """Find activities that could potentially run in parallel."""
    groups: list[str] = []
    dep_targets: dict[str, set[str]] = {}

    for activity in activities:
        for dep in activity.get("depends_on", []):
            parent = dep["activity"]
            dep_targets.setdefault(parent, set()).add(activity["name"])

    for parent, children in dep_targets.items():
        if len(children) > 1:
            independent = []
            child_list = list(children)
            for i, child_a in enumerate(child_list):
                is_independent = True
                child_a_deps = set()
                for a in activities:
                    if a["name"] == child_a:
                        child_a_deps = {
                            d["activity"] for d in a.get("depends_on", [])
                        }
                for child_b in child_list[i + 1 :]:
                    if child_b in child_a_deps:
                        is_independent = False
                        break
                if is_independent:
                    independent.append(child_a)
            if len(independent) > 1:
                groups.extend(independent)

    return groups


def _estimate_improvement(optimizations: list[dict[str, Any]]) -> str:
    """Estimate overall improvement from applying optimizations."""
    high_impact = sum(1 for o in optimizations if o.get("impact") == "high")
    medium_impact = sum(
        1 for o in optimizations if o.get("impact") == "medium"
    )

    if high_impact >= 3:
        return "Significant improvement expected (40-60% faster execution)"
    if high_impact >= 1:
        return "Moderate improvement expected (20-40% faster execution)"
    if medium_impact >= 2:
        return "Modest improvement expected (10-20% faster execution)"
    return "Minor improvements possible"


def _cost_analysis(
    parsed_data: dict[str, Any],
    optimizations: list[dict[str, Any]],
) -> str:
    """Generate cost analysis summary."""
    activity_count = parsed_data.get("activity_count", 0)
    copy_opts = sum(
        1
        for o in optimizations
        if o.get("category") in ("incremental_loading", "parallelization")
    )

    parts = []
    if copy_opts:
        parts.append(
            f"Applying {copy_opts} data movement optimizations can reduce "
            "Azure Integration Runtime costs."
        )
    if activity_count > 10:
        parts.append(
            "Consider consolidating activities to reduce orchestration overhead."
        )

    return " ".join(parts) if parts else "No significant cost savings identified."


def _get_ai_optimizations(
    parsed_data: dict[str, Any],
    analysis: dict[str, Any] | None,
) -> dict[str, Any]:
    """Get AI-powered optimization suggestions."""
    system_prompt = (
        "You are a data engineering optimization expert. Given a pipeline "
        "definition and its analysis, suggest specific optimizations. "
        "Return a JSON object with:\n"
        "- optimizations: array of {category, description, impact, "
        "suggested_change, explanation}\n"
        "- estimated_improvement: text summary\n"
        "Impact levels: high, medium, low\n"
        "Focus on: performance, cost reduction, reliability, "
        "maintainability, and best practices."
    )
    context = {
        "pipeline": parsed_data,
        "analysis": analysis or {},
    }
    user_prompt = (
        f"Optimize this pipeline:\n{json.dumps(context, indent=2)}"
    )
    return structured_completion(system_prompt, user_prompt)
