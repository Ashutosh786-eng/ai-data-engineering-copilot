"""Pipeline parsing service for ADF, Synapse, and Logic Apps."""

from __future__ import annotations

from typing import Any


def detect_pipeline_type(data: dict[str, Any]) -> str:
    """Auto-detect the pipeline type from JSON structure."""
    if "properties" in data:
        props = data["properties"]
        if "activities" in props:
            if data.get("type", "").startswith("Microsoft.Synapse"):
                return "synapse"
            return "adf"
        if "definition" in props:
            return "logic_app"

    if "activities" in data:
        return "adf"
    if "definition" in data:
        return "logic_app"

    return "adf"


def parse_adf_pipeline(data: dict[str, Any]) -> dict[str, Any]:
    """Parse an Azure Data Factory pipeline definition."""
    properties = data.get("properties", data)
    activities = properties.get("activities", [])
    parameters = properties.get("parameters", {})
    variables = properties.get("variables", {})

    parsed_activities = []
    for activity in activities:
        parsed = {
            "name": activity.get("name", "Unknown"),
            "type": activity.get("type", "Unknown"),
            "depends_on": [
                {
                    "activity": dep.get("activity", ""),
                    "conditions": dep.get("dependencyConditions", ["Succeeded"]),
                }
                for dep in activity.get("dependsOn", [])
            ],
            "inputs": [
                ds.get("referenceName", "")
                for ds in activity.get("inputs", [])
            ],
            "outputs": [
                ds.get("referenceName", "")
                for ds in activity.get("outputs", [])
            ],
            "policy": activity.get("policy", {}),
            "type_properties": activity.get("typeProperties", {}),
        }
        parsed_activities.append(parsed)

    return {
        "name": data.get("name", properties.get("name", "Unnamed Pipeline")),
        "type": "adf",
        "activities": parsed_activities,
        "parameters": parameters,
        "variables": variables,
        "activity_count": len(parsed_activities),
    }


def parse_synapse_pipeline(data: dict[str, Any]) -> dict[str, Any]:
    """Parse a Synapse Analytics pipeline definition."""
    properties = data.get("properties", data)
    activities = properties.get("activities", [])

    parsed_activities = []
    for activity in activities:
        parsed = {
            "name": activity.get("name", "Unknown"),
            "type": activity.get("type", "Unknown"),
            "depends_on": [
                {
                    "activity": dep.get("activity", ""),
                    "conditions": dep.get("dependencyConditions", ["Succeeded"]),
                }
                for dep in activity.get("dependsOn", [])
            ],
            "type_properties": activity.get("typeProperties", {}),
            "linked_service": activity.get("linkedServiceName", {}).get(
                "referenceName", ""
            ),
        }

        if activity.get("type") == "SqlPoolStoredProcedureActivity":
            parsed["stored_procedure"] = (
                activity.get("typeProperties", {}).get("storedProcedureName", "")
            )

        if activity.get("type") == "SynapseNotebook":
            parsed["notebook"] = (
                activity.get("typeProperties", {})
                .get("notebook", {})
                .get("referenceName", "")
            )

        parsed_activities.append(parsed)

    return {
        "name": data.get("name", properties.get("name", "Unnamed Pipeline")),
        "type": "synapse",
        "activities": parsed_activities,
        "parameters": properties.get("parameters", {}),
        "variables": properties.get("variables", {}),
        "activity_count": len(parsed_activities),
    }


def parse_logic_app(data: dict[str, Any]) -> dict[str, Any]:
    """Parse a Logic App workflow definition."""
    properties = data.get("properties", data)
    definition = properties.get("definition", properties)

    triggers = definition.get("triggers", {})
    actions = definition.get("actions", {})

    parsed_triggers = []
    for name, trigger in triggers.items():
        parsed_triggers.append(
            {
                "name": name,
                "type": trigger.get("type", "Unknown"),
                "kind": trigger.get("kind", ""),
                "inputs": trigger.get("inputs", {}),
            }
        )

    parsed_actions = []
    for name, action in actions.items():
        run_after = action.get("runAfter", {})
        depends_on = []
        for dep_name, conditions in run_after.items():
            depends_on.append(
                {"activity": dep_name, "conditions": conditions}
            )

        parsed_actions.append(
            {
                "name": name,
                "type": action.get("type", "Unknown"),
                "depends_on": depends_on,
                "inputs": action.get("inputs", {}),
                "kind": action.get("kind", ""),
            }
        )

    return {
        "name": data.get("name", "Unnamed Logic App"),
        "type": "logic_app",
        "triggers": parsed_triggers,
        "actions": parsed_actions,
        "parameters": definition.get("parameters", {}),
        "activity_count": len(parsed_actions) + len(parsed_triggers),
    }


def parse_pipeline(
    data: dict[str, Any], pipeline_type: str | None = None
) -> dict[str, Any]:
    """Parse a pipeline definition based on its type."""
    if pipeline_type is None:
        pipeline_type = detect_pipeline_type(data)

    parsers = {
        "adf": parse_adf_pipeline,
        "synapse": parse_synapse_pipeline,
        "logic_app": parse_logic_app,
    }

    parser = parsers.get(pipeline_type, parse_adf_pipeline)
    return parser(data)
