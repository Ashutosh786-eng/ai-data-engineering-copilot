"""Pipeline export service for generating optimized JSON."""

from __future__ import annotations

import copy
from typing import Any


def export_optimized_pipeline(
    raw_json: dict[str, Any],
    optimizations: dict[str, Any],
) -> dict[str, Any]:
    """Apply optimizations and export the updated pipeline JSON."""
    optimized = copy.deepcopy(raw_json)
    changes_applied: list[str] = []

    properties = optimized.get("properties", optimized)
    activities = properties.get("activities", [])

    for activity in activities:
        # Add retry policies where missing
        if "policy" not in activity:
            activity["policy"] = {}
        if "retry" not in activity.get("policy", {}):
            activity["policy"]["retry"] = 3
            activity["policy"]["retryIntervalInSeconds"] = 30
            changes_applied.append(
                f"Added retry policy to '{activity.get('name', 'Unknown')}'"
            )

        # Add timeout where missing
        if "timeout" not in activity.get("policy", {}):
            activity["policy"]["timeout"] = "01:00:00"
            changes_applied.append(
                f"Added timeout to '{activity.get('name', 'Unknown')}'"
            )

    # Add parameters section if missing
    if "parameters" not in properties:
        properties["parameters"] = {}
        changes_applied.append("Added parameters section to pipeline")

    # Add annotations for tracking
    if "annotations" not in properties:
        properties["annotations"] = []
    properties["annotations"].append("optimized-by-copilot")
    changes_applied.append("Added optimization tracking annotation")

    return {
        "pipeline_id": "",
        "optimized_json": optimized,
        "changes_applied": changes_applied,
    }
