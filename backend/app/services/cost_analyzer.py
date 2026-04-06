"""Cost optimization analysis service for Azure data pipelines."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

# Azure pricing tiers (approximate, for estimation)
AZURE_PRICING = {
    "adf": {
        "orchestration_per_1k": 1.00,  # per 1000 activity runs
        "data_movement_per_diu_hour": 0.25,  # per DIU-hour
        "data_flow_per_vcore_hour": 0.268,  # per vCore-hour
        "pipeline_per_1k": 1.00,  # per 1000 runs
        "self_hosted_ir_per_hour": 0.10,
    },
    "synapse": {
        "dedicated_pool_per_dwu_hour": 1.20,  # per 100 DWU/hour
        "serverless_per_tb_processed": 5.00,  # per TB
        "spark_pool_per_vcore_hour": 0.16,
        "pipeline_per_1k": 1.00,
        "data_flow_per_vcore_hour": 0.268,
    },
    "logic_app": {
        "standard_per_execution": 0.000025,  # per action execution
        "connector_per_execution": 0.000125,  # per connector call
        "enterprise_per_execution": 0.001,  # per enterprise connector
    },
}


def analyze_costs(
    parsed_data: dict[str, Any],
    optimization_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Analyze pipeline costs and provide optimization recommendations."""
    pipeline_type = parsed_data.get("type", "adf")

    current_estimate = _estimate_current_costs(parsed_data, pipeline_type)
    optimized_estimate = _estimate_optimized_costs(
        parsed_data, optimization_data, pipeline_type
    )
    recommendations = _generate_cost_recommendations(
        parsed_data, pipeline_type
    )
    tier_advice = _get_tier_recommendations(parsed_data, pipeline_type)

    savings_pct = 0.0
    if current_estimate["total_monthly"] > 0:
        savings_pct = round(
            (1 - optimized_estimate["total_monthly"] / current_estimate["total_monthly"])
            * 100,
            1,
        )

    return {
        "pipeline_type": pipeline_type,
        "current_estimate": current_estimate,
        "optimized_estimate": optimized_estimate,
        "potential_savings_percent": savings_pct,
        "recommendations": recommendations,
        "tier_advice": tier_advice,
    }


def _estimate_current_costs(
    parsed_data: dict[str, Any], pipeline_type: str
) -> dict[str, Any]:
    """Estimate current monthly costs for the pipeline."""
    activities = parsed_data.get("activities", [])
    actions = parsed_data.get("actions", [])
    pricing = AZURE_PRICING.get(pipeline_type, AZURE_PRICING["adf"])

    runs_per_day = 1  # assume daily execution
    runs_per_month = runs_per_day * 30

    if pipeline_type == "logic_app":
        action_count = len(actions)
        http_actions = sum(1 for a in actions if a.get("type") == "Http")
        standard_actions = action_count - http_actions

        monthly_cost = (
            standard_actions * runs_per_month * pricing["standard_per_execution"]
            + http_actions * runs_per_month * pricing["connector_per_execution"]
        )

        return {
            "total_monthly": round(monthly_cost, 2),
            "breakdown": {
                "action_executions": round(
                    standard_actions * runs_per_month * pricing["standard_per_execution"], 2
                ),
                "connector_calls": round(
                    http_actions * runs_per_month * pricing["connector_per_execution"], 2
                ),
            },
            "assumptions": {
                "runs_per_day": runs_per_day,
                "action_count": action_count,
            },
        }

    # ADF / Synapse estimation
    copy_activities = [a for a in activities if "Copy" in a.get("type", "")]
    dataflow_activities = [a for a in activities if "DataFlow" in a.get("type", "")]
    other_activities = len(activities) - len(copy_activities) - len(dataflow_activities)

    # Estimate execution durations (minutes)
    copy_duration_min = len(copy_activities) * 10  # 10 min per copy avg
    dataflow_duration_min = len(dataflow_activities) * 20  # 20 min avg
    diu_count = max(4, len(copy_activities) * 4)  # 4 DIU per copy default

    orchestration_cost = (
        len(activities) * runs_per_month * pricing.get("orchestration_per_1k", 1.0) / 1000
    )
    data_movement_cost = (
        copy_duration_min / 60 * diu_count * runs_per_month
        * pricing.get("data_movement_per_diu_hour", 0.25)
    )
    data_flow_cost = (
        dataflow_duration_min / 60 * 8 * runs_per_month  # 8 vCores default
        * pricing.get("data_flow_per_vcore_hour", 0.268)
    )

    total = orchestration_cost + data_movement_cost + data_flow_cost

    return {
        "total_monthly": round(total, 2),
        "breakdown": {
            "orchestration": round(orchestration_cost, 2),
            "data_movement": round(data_movement_cost, 2),
            "data_flow": round(data_flow_cost, 2),
        },
        "assumptions": {
            "runs_per_day": runs_per_day,
            "copy_activities": len(copy_activities),
            "dataflow_activities": len(dataflow_activities),
            "diu_count": diu_count,
            "avg_copy_duration_min": 10,
            "avg_dataflow_duration_min": 20,
        },
    }


def _estimate_optimized_costs(
    parsed_data: dict[str, Any],
    optimization_data: dict[str, Any] | None,
    pipeline_type: str,
) -> dict[str, Any]:
    """Estimate costs after applying optimizations."""
    current = _estimate_current_costs(parsed_data, pipeline_type)

    if not optimization_data or not optimization_data.get("optimizations"):
        return current

    optimizations = optimization_data["optimizations"]
    reduction_factor = 1.0

    for opt in optimizations:
        category = opt.get("category", "")
        impact = opt.get("impact", "low")

        if category == "incremental_loading":
            reduction_factor *= 0.4 if impact == "high" else 0.7
        elif category == "parallelization":
            reduction_factor *= 0.7  # faster execution = less compute time
        elif category == "caching":
            reduction_factor *= 0.9
        elif category == "partitioning":
            reduction_factor *= 0.8

    optimized_total = current["total_monthly"] * reduction_factor
    optimized_breakdown = {
        k: round(v * reduction_factor, 2)
        for k, v in current["breakdown"].items()
    }

    return {
        "total_monthly": round(optimized_total, 2),
        "breakdown": optimized_breakdown,
        "assumptions": current["assumptions"],
    }


def _generate_cost_recommendations(
    parsed_data: dict[str, Any], pipeline_type: str
) -> list[dict[str, Any]]:
    """Generate cost optimization recommendations."""
    recommendations: list[dict[str, Any]] = []
    activities = parsed_data.get("activities", [])
    actions = parsed_data.get("actions", [])

    if pipeline_type in ("adf", "synapse"):
        # Check for full-table copies
        full_copies = [
            a for a in activities
            if "Copy" in a.get("type", "")
            and not a.get("type_properties", {}).get("source", {}).get("sqlReaderQuery")
        ]
        if full_copies:
            recommendations.append(
                {
                    "title": "Switch to Incremental Loading",
                    "impact": "high",
                    "estimated_savings": "40-60%",
                    "description": (
                        f"{len(full_copies)} copy activities load full tables. "
                        "Incremental loading with watermark columns can reduce "
                        "data movement costs by 40-60%."
                    ),
                    "activities_affected": [a["name"] for a in full_copies],
                }
            )

        # Check DIU optimization
        copy_count = sum(1 for a in activities if "Copy" in a.get("type", ""))
        if copy_count > 0:
            recommendations.append(
                {
                    "title": "Optimize Data Integration Units (DIU)",
                    "impact": "medium",
                    "estimated_savings": "15-30%",
                    "description": (
                        "Review DIU allocation for copy activities. Auto DIU "
                        "can over-provision. Profile each copy activity and "
                        "set optimal DIU counts based on data volume."
                    ),
                    "activities_affected": [
                        a["name"] for a in activities if "Copy" in a.get("type", "")
                    ],
                }
            )

        # Check for DataFlow optimization
        dataflow_count = sum(1 for a in activities if "DataFlow" in a.get("type", ""))
        if dataflow_count > 0:
            recommendations.append(
                {
                    "title": "Optimize DataFlow Compute",
                    "impact": "medium",
                    "estimated_savings": "20-40%",
                    "description": (
                        "DataFlow activities use vCore-hour billing. Consider "
                        "using Time-to-Live (TTL) for the debug cluster, and "
                        "right-size the core count based on data volumes."
                    ),
                    "activities_affected": [
                        a["name"] for a in activities if "DataFlow" in a.get("type", "")
                    ],
                }
            )

        # Check scheduling optimization
        if len(activities) > 5:
            recommendations.append(
                {
                    "title": "Schedule During Off-Peak Hours",
                    "impact": "low",
                    "estimated_savings": "5-10%",
                    "description": (
                        "Running pipelines during off-peak hours can reduce "
                        "costs when using reserved capacity pricing. Consider "
                        "Azure Reserved Instances for predictable workloads."
                    ),
                    "activities_affected": [],
                }
            )

    elif pipeline_type == "logic_app":
        http_actions = [a for a in actions if a.get("type") == "Http"]
        if len(http_actions) > 5:
            recommendations.append(
                {
                    "title": "Batch HTTP Actions",
                    "impact": "high",
                    "estimated_savings": "30-50%",
                    "description": (
                        f"Found {len(http_actions)} HTTP actions. Consolidate "
                        "into batch API calls or use Azure Functions to reduce "
                        "per-action execution costs."
                    ),
                    "activities_affected": [a["name"] for a in http_actions],
                }
            )

        if len(actions) > 10:
            recommendations.append(
                {
                    "title": "Consider Standard Logic App",
                    "impact": "medium",
                    "estimated_savings": "20-40%",
                    "description": (
                        "For high-volume workflows, Standard Logic Apps offer "
                        "better pricing with included action executions and "
                        "dedicated hosting."
                    ),
                    "activities_affected": [],
                }
            )

    return recommendations


def _get_tier_recommendations(
    parsed_data: dict[str, Any], pipeline_type: str
) -> list[dict[str, str]]:
    """Recommend Azure service tiers based on usage patterns."""
    advice: list[dict[str, str]] = []
    activity_count = parsed_data.get("activity_count", 0)

    if pipeline_type == "adf":
        if activity_count > 15:
            advice.append(
                {
                    "service": "Azure Data Factory",
                    "recommendation": (
                        "Consider ADF Managed VNet for complex pipelines "
                        "with many activities. This provides better security "
                        "and can reduce egress costs."
                    ),
                }
            )
        advice.append(
            {
                "service": "Integration Runtime",
                "recommendation": (
                    "Use Azure IR with auto-resolve region for cost "
                    "optimization. Self-hosted IR has additional compute "
                    "costs but may reduce data transfer charges."
                ),
            }
        )

    elif pipeline_type == "synapse":
        advice.append(
            {
                "service": "Synapse SQL Pool",
                "recommendation": (
                    "Use Serverless SQL Pool for ad-hoc queries and "
                    "Dedicated SQL Pool only for predictable, high-frequency "
                    "workloads. Pause Dedicated Pools when not in use."
                ),
            }
        )
        advice.append(
            {
                "service": "Synapse Spark Pool",
                "recommendation": (
                    "Enable auto-pause and auto-scale for Spark pools. "
                    "Use spot instances for fault-tolerant batch workloads "
                    "to reduce costs by up to 80%."
                ),
            }
        )

    elif pipeline_type == "logic_app":
        advice.append(
            {
                "service": "Logic Apps",
                "recommendation": (
                    "For workflows running >1000 times/day, migrate to "
                    "Standard plan. For low-volume workflows, Consumption "
                    "plan is more cost-effective."
                ),
            }
        )

    return advice
