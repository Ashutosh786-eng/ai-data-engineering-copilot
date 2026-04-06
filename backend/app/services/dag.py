"""DAG construction service for pipeline visualization."""

from __future__ import annotations

from typing import Any

ACTIVITY_TYPE_COLORS = {
    "Copy": "#4CAF50",
    "DataFlow": "#2196F3",
    "ExecutePipeline": "#FF9800",
    "ForEach": "#9C27B0",
    "IfCondition": "#F44336",
    "Until": "#795548",
    "Wait": "#607D8B",
    "SetVariable": "#00BCD4",
    "AppendVariable": "#009688",
    "Lookup": "#3F51B5",
    "GetMetadata": "#8BC34A",
    "WebActivity": "#E91E63",
    "SqlPoolStoredProcedureActivity": "#FF5722",
    "SynapseNotebook": "#673AB7",
    "SparkJob": "#FFC107",
    "SqlServerStoredProcedure": "#FF5722",
    "Http": "#E91E63",
    "Response": "#00BCD4",
    "Compose": "#8BC34A",
    "InitializeVariable": "#009688",
    "Condition": "#F44336",
    "Switch": "#FF9800",
}


def build_dag(parsed_data: dict[str, Any]) -> dict[str, Any]:
    """Build a DAG representation from parsed pipeline data."""
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    node_ids: set[str] = set()

    pipeline_type = parsed_data.get("type", "adf")

    if pipeline_type == "logic_app":
        return _build_logic_app_dag(parsed_data)

    activities = parsed_data.get("activities", [])

    for activity in activities:
        node_id = _sanitize_id(activity["name"])
        activity_type = activity.get("type", "Unknown")
        base_type = activity_type.split("Activity")[0] if "Activity" in activity_type else activity_type

        nodes.append(
            {
                "id": node_id,
                "label": activity["name"],
                "type": base_type,
                "metadata": {
                    "full_type": activity_type,
                    "inputs": activity.get("inputs", []),
                    "outputs": activity.get("outputs", []),
                    "color": ACTIVITY_TYPE_COLORS.get(
                        base_type,
                        ACTIVITY_TYPE_COLORS.get(activity_type, "#757575"),
                    ),
                },
            }
        )
        node_ids.add(node_id)

    for activity in activities:
        target_id = _sanitize_id(activity["name"])
        for dep in activity.get("depends_on", []):
            source_id = _sanitize_id(dep["activity"])
            if source_id in node_ids:
                conditions = dep.get("conditions", ["Succeeded"])
                edges.append(
                    {
                        "source": source_id,
                        "target": target_id,
                        "label": ", ".join(conditions),
                    }
                )

    return {"nodes": nodes, "edges": edges}


def _build_logic_app_dag(parsed_data: dict[str, Any]) -> dict[str, Any]:
    """Build a DAG for Logic App workflows."""
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    node_ids: set[str] = set()

    for trigger in parsed_data.get("triggers", []):
        node_id = _sanitize_id(trigger["name"])
        nodes.append(
            {
                "id": node_id,
                "label": trigger["name"],
                "type": "Trigger",
                "metadata": {
                    "full_type": trigger.get("type", "Unknown"),
                    "color": "#FF5722",
                    "is_trigger": True,
                },
            }
        )
        node_ids.add(node_id)

    for action in parsed_data.get("actions", []):
        node_id = _sanitize_id(action["name"])
        action_type = action.get("type", "Unknown")

        nodes.append(
            {
                "id": node_id,
                "label": action["name"],
                "type": action_type,
                "metadata": {
                    "full_type": action_type,
                    "color": ACTIVITY_TYPE_COLORS.get(action_type, "#757575"),
                },
            }
        )
        node_ids.add(node_id)

    trigger_ids = [
        _sanitize_id(t["name"]) for t in parsed_data.get("triggers", [])
    ]
    for action in parsed_data.get("actions", []):
        target_id = _sanitize_id(action["name"])
        deps = action.get("depends_on", [])

        if not deps and trigger_ids:
            for tid in trigger_ids:
                edges.append(
                    {"source": tid, "target": target_id, "label": "triggers"}
                )
        else:
            for dep in deps:
                source_id = _sanitize_id(dep["activity"])
                if source_id in node_ids:
                    conditions = dep.get("conditions", ["Succeeded"])
                    edges.append(
                        {
                            "source": source_id,
                            "target": target_id,
                            "label": ", ".join(conditions),
                        }
                    )

    return {"nodes": nodes, "edges": edges}


def _sanitize_id(name: str) -> str:
    """Convert a name to a valid node ID."""
    return name.replace(" ", "_").replace("-", "_").lower()
