"""Pipeline analysis service for detecting inefficiencies."""

from __future__ import annotations

import json
from typing import Any

from app.utils.llm import structured_completion


def analyze_pipeline(parsed_data: dict[str, Any]) -> dict[str, Any]:
    """Analyze a pipeline for inefficiencies and issues."""
    issues: list[dict[str, Any]] = []
    pipeline_type = parsed_data.get("type", "adf")

    if pipeline_type == "logic_app":
        issues.extend(_analyze_logic_app(parsed_data))
    else:
        issues.extend(_analyze_data_pipeline(parsed_data))

    issues.extend(_check_common_issues(parsed_data))

    score = _calculate_health_score(issues)
    summary = _generate_summary(issues, score)

    result = {
        "pipeline_id": "",
        "issues": issues,
        "summary": summary,
        "score": score,
    }

    ai_analysis = _get_ai_analysis(parsed_data)
    if ai_analysis and "issues" in ai_analysis:
        result["issues"].extend(ai_analysis["issues"])
        result["score"] = min(result["score"], ai_analysis.get("score", score))
        result["summary"] = ai_analysis.get("summary", summary)

    return result


def _analyze_data_pipeline(parsed_data: dict[str, Any]) -> list[dict[str, Any]]:
    """Analyze ADF/Synapse pipeline activities."""
    issues: list[dict[str, Any]] = []
    activities = parsed_data.get("activities", [])

    # Check for redundant copy activities
    copy_activities = [a for a in activities if "Copy" in a.get("type", "")]
    if len(copy_activities) > 3:
        issues.append(
            {
                "severity": "warning",
                "category": "redundant_transformation",
                "message": (
                    f"Found {len(copy_activities)} copy activities. "
                    "Consider consolidating data movements."
                ),
                "location": "pipeline",
                "suggestion": (
                    "Use a single Copy activity with a mapping data flow "
                    "to combine multiple copy operations."
                ),
            }
        )

    # Check for missing retry policies
    for activity in activities:
        policy = activity.get("policy", {})
        if not policy.get("retry"):
            issues.append(
                {
                    "severity": "warning",
                    "category": "reliability",
                    "message": (
                        f"Activity '{activity['name']}' has no retry policy."
                    ),
                    "location": activity["name"],
                    "suggestion": (
                        "Add a retry policy with at least 2 retries and "
                        "exponential backoff to handle transient failures."
                    ),
                }
            )

    # Check for sequential dependencies that could be parallelized
    activities_with_deps = [
        a for a in activities if a.get("depends_on")
    ]
    activities_without_deps = [
        a for a in activities if not a.get("depends_on")
    ]

    if len(activities_without_deps) <= 1 and len(activities) > 3:
        chain_length = _find_longest_chain(activities)
        if chain_length > 4:
            issues.append(
                {
                    "severity": "warning",
                    "category": "performance",
                    "message": (
                        f"Pipeline has a sequential chain of {chain_length} "
                        "activities. Consider parallelizing independent steps."
                    ),
                    "location": "pipeline",
                    "suggestion": (
                        "Review dependencies and run independent activities "
                        "in parallel to reduce total execution time."
                    ),
                }
            )

    # Check for costly operations
    for activity in activities:
        type_props = activity.get("type_properties", {})

        # Check for full table copies without filtering
        if "Copy" in activity.get("type", ""):
            source = type_props.get("source", {})
            if not source.get("sqlReaderQuery") and not source.get("query"):
                issues.append(
                    {
                        "severity": "info",
                        "category": "costly_operation",
                        "message": (
                            f"Copy activity '{activity['name']}' copies "
                            "entire table without filtering."
                        ),
                        "location": activity["name"],
                        "suggestion": (
                            "Add a WHERE clause or incremental loading pattern "
                            "to reduce data volume and costs."
                        ),
                    }
                )

        # Check for bad join patterns in DataFlow
        if "DataFlow" in activity.get("type", ""):
            issues.append(
                {
                    "severity": "info",
                    "category": "performance",
                    "message": (
                        f"DataFlow activity '{activity['name']}' detected. "
                        "Verify join strategies for large datasets."
                    ),
                    "location": activity["name"],
                    "suggestion": (
                        "Use broadcast joins for small-to-large table joins. "
                        "Ensure join keys are indexed."
                    ),
                }
            )

    # Check for missing timeout settings
    for activity in activities:
        policy = activity.get("policy", {})
        if not policy.get("timeout"):
            issues.append(
                {
                    "severity": "info",
                    "category": "reliability",
                    "message": (
                        f"Activity '{activity['name']}' has no timeout configured."
                    ),
                    "location": activity["name"],
                    "suggestion": (
                        "Set a timeout to prevent runaway activities from "
                        "consuming resources indefinitely."
                    ),
                }
            )

    return issues


def _analyze_logic_app(parsed_data: dict[str, Any]) -> list[dict[str, Any]]:
    """Analyze Logic App workflow."""
    issues: list[dict[str, Any]] = []
    actions = parsed_data.get("actions", [])

    http_actions = [a for a in actions if a.get("type") == "Http"]
    if len(http_actions) > 5:
        issues.append(
            {
                "severity": "warning",
                "category": "performance",
                "message": (
                    f"Found {len(http_actions)} HTTP actions. "
                    "Consider batching API calls."
                ),
                "location": "workflow",
                "suggestion": (
                    "Use batch processing or Azure Functions to consolidate "
                    "multiple HTTP calls into fewer operations."
                ),
            }
        )

    for action in actions:
        if action.get("type") == "Http":
            inputs = action.get("inputs", {})
            if not inputs.get("retryPolicy"):
                issues.append(
                    {
                        "severity": "warning",
                        "category": "reliability",
                        "message": (
                            f"HTTP action '{action['name']}' has no retry policy."
                        ),
                        "location": action["name"],
                        "suggestion": "Add retry policy for HTTP calls.",
                    }
                )

    return issues


def _check_common_issues(parsed_data: dict[str, Any]) -> list[dict[str, Any]]:
    """Check for issues common to all pipeline types."""
    issues: list[dict[str, Any]] = []

    activity_count = parsed_data.get("activity_count", 0)
    if activity_count > 20:
        issues.append(
            {
                "severity": "warning",
                "category": "maintainability",
                "message": (
                    f"Pipeline has {activity_count} activities. "
                    "Consider breaking it into smaller sub-pipelines."
                ),
                "location": "pipeline",
                "suggestion": (
                    "Split complex pipelines into modular sub-pipelines "
                    "for better maintainability and debugging."
                ),
            }
        )

    if not parsed_data.get("parameters"):
        issues.append(
            {
                "severity": "info",
                "category": "maintainability",
                "message": "Pipeline uses no parameters.",
                "location": "pipeline",
                "suggestion": (
                    "Parameterize environment-specific values (connection "
                    "strings, file paths) for easier deployment across environments."
                ),
            }
        )

    return issues


def _find_longest_chain(activities: list[dict[str, Any]]) -> int:
    """Find the longest sequential chain in the pipeline."""
    dep_map: dict[str, list[str]] = {}
    for activity in activities:
        name = activity["name"]
        deps = [d["activity"] for d in activity.get("depends_on", [])]
        dep_map[name] = deps

    def chain_length(name: str, visited: set[str]) -> int:
        if name in visited:
            return 0
        visited.add(name)
        deps = dep_map.get(name, [])
        if not deps:
            return 1
        return 1 + max(
            chain_length(d, visited) for d in deps if d in dep_map
        )

    if not dep_map:
        return 0

    return max(chain_length(name, set()) for name in dep_map)


def _calculate_health_score(issues: list[dict[str, Any]]) -> int:
    """Calculate a health score based on issues found."""
    score = 100
    for issue in issues:
        severity = issue.get("severity", "info")
        if severity == "critical":
            score -= 20
        elif severity == "warning":
            score -= 10
        elif severity == "info":
            score -= 3
    return max(0, min(100, score))


def _generate_summary(issues: list[dict[str, Any]], score: int) -> str:
    """Generate a human-readable summary of the analysis."""
    critical = sum(1 for i in issues if i["severity"] == "critical")
    warnings = sum(1 for i in issues if i["severity"] == "warning")
    info = sum(1 for i in issues if i["severity"] == "info")

    parts = []
    if critical:
        parts.append(f"{critical} critical issue(s)")
    if warnings:
        parts.append(f"{warnings} warning(s)")
    if info:
        parts.append(f"{info} informational finding(s)")

    issue_text = ", ".join(parts) if parts else "no issues"

    if score >= 90:
        grade = "Excellent"
    elif score >= 70:
        grade = "Good"
    elif score >= 50:
        grade = "Fair"
    else:
        grade = "Needs Improvement"

    return (
        f"Pipeline health score: {score}/100 ({grade}). "
        f"Found {issue_text}."
    )


def _get_ai_analysis(parsed_data: dict[str, Any]) -> dict[str, Any]:
    """Get AI-powered analysis of the pipeline."""
    system_prompt = (
        "You are a data engineering expert. Analyze the following pipeline "
        "definition and identify inefficiencies, potential issues, and "
        "optimization opportunities. Return a JSON object with:\n"
        "- issues: array of {severity, category, message, location, suggestion}\n"
        "- score: integer 0-100 health score\n"
        "- summary: brief text summary\n"
        "Severity levels: critical, warning, info\n"
        "Categories: redundant_transformation, missing_index, bad_join, "
        "costly_operation, performance, reliability, maintainability, security"
    )
    user_prompt = f"Analyze this pipeline:\n{json.dumps(parsed_data, indent=2)}"

    return structured_completion(system_prompt, user_prompt)
