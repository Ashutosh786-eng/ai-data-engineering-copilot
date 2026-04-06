"""Pipeline auto-debugging service for detecting failure causes."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from app.utils.llm import chat_completion

logger = logging.getLogger(__name__)

# Common Azure Data Factory / Synapse error patterns
ERROR_PATTERNS: list[dict[str, Any]] = [
    {
        "pattern": r"timeout|timed?\s*out",
        "category": "timeout",
        "title": "Activity Timeout",
        "root_cause": (
            "The activity exceeded its configured timeout or the default "
            "timeout of 7 days. This often happens with large data copies, "
            "slow queries, or unresponsive external services."
        ),
        "fix_steps": [
            "Increase the timeout in the activity's policy settings",
            "Optimize the underlying query or data movement",
            "Check if the source/sink systems are under heavy load",
            "Consider partitioning the data for parallel processing",
        ],
        "prevention": [
            "Set explicit timeouts on all activities",
            "Monitor activity duration trends",
            "Implement incremental loading to reduce data volumes",
        ],
    },
    {
        "pattern": r"connection\s*(refused|reset|failed|error)|cannot\s*connect",
        "category": "connectivity",
        "title": "Connection Failure",
        "root_cause": (
            "The pipeline could not establish a connection to the source or "
            "sink system. Common causes include network issues, firewall rules, "
            "expired credentials, or service outages."
        ),
        "fix_steps": [
            "Verify the connection string and credentials in the linked service",
            "Check firewall rules and network security groups",
            "Ensure the Integration Runtime has network access to the target",
            "Test connectivity using the 'Test Connection' feature in ADF",
        ],
        "prevention": [
            "Use Managed Private Endpoints for secure connectivity",
            "Set up monitoring alerts for linked service health",
            "Rotate credentials before they expire",
            "Use Azure Key Vault for credential management",
        ],
    },
    {
        "pattern": r"authentication|unauthorized|401|403|forbidden|access\s*denied",
        "category": "authentication",
        "title": "Authentication / Authorization Failure",
        "root_cause": (
            "The credentials used to access the data source are invalid, "
            "expired, or lack the required permissions."
        ),
        "fix_steps": [
            "Verify credentials in the linked service configuration",
            "Check that the service principal or managed identity has the required roles",
            "Regenerate access keys if they have been rotated",
            "Verify Azure RBAC assignments on the target resource",
        ],
        "prevention": [
            "Use Managed Identity instead of connection strings where possible",
            "Set up credential rotation alerts in Azure Key Vault",
            "Use least-privilege RBAC assignments",
            "Implement regular access reviews",
        ],
    },
    {
        "pattern": r"out\s*of\s*memory|oom|memory\s*(error|exceeded|limit)",
        "category": "memory",
        "title": "Out of Memory Error",
        "root_cause": (
            "The activity ran out of memory during execution. This typically "
            "happens with large DataFlow transformations, complex joins on "
            "unpartitioned data, or insufficient cluster sizing."
        ),
        "fix_steps": [
            "Increase the Integration Runtime memory allocation",
            "Optimize DataFlow transformations to reduce memory footprint",
            "Partition data to process smaller chunks",
            "Use broadcast joins only for small reference tables",
        ],
        "prevention": [
            "Monitor memory usage metrics on Integration Runtime",
            "Profile data volumes before pipeline deployment",
            "Use optimized data types (avoid strings for numeric data)",
            "Test with production-scale data in a staging environment",
        ],
    },
    {
        "pattern": r"deadlock|lock\s*timeout|blocking",
        "category": "concurrency",
        "title": "Database Deadlock / Lock Contention",
        "root_cause": (
            "Multiple processes attempted to acquire conflicting locks on "
            "the same database resources, resulting in a deadlock."
        ),
        "fix_steps": [
            "Identify the conflicting queries using sys.dm_exec_requests",
            "Ensure consistent lock ordering across all queries",
            "Reduce transaction scope to minimize lock duration",
            "Add retry logic with exponential backoff for deadlock errors",
        ],
        "prevention": [
            "Use SNAPSHOT isolation level where appropriate",
            "Schedule conflicting pipelines to run at different times",
            "Add proper indexing to reduce lock escalation",
            "Use NOLOCK hints only for read-only reporting queries",
        ],
    },
    {
        "pattern": r"schema\s*(mismatch|change|drift)|column\s*(not\s*found|missing)",
        "category": "schema",
        "title": "Schema Mismatch / Drift",
        "root_cause": (
            "The source or sink schema has changed since the pipeline was "
            "last configured, causing column mapping failures."
        ),
        "fix_steps": [
            "Compare current schema with the dataset definition",
            "Update column mappings in the Copy or DataFlow activity",
            "Refresh the dataset schema in ADF",
            "Check if any upstream process altered the table structure",
        ],
        "prevention": [
            "Implement schema validation checks at pipeline start",
            "Use schema-on-read patterns where possible",
            "Set up alerts for schema changes in source systems",
            "Version your dataset definitions alongside pipeline code",
        ],
    },
    {
        "pattern": r"data\s*type|type\s*(conversion|cast|mismatch)|truncat",
        "category": "data_type",
        "title": "Data Type Conversion Error",
        "root_cause": (
            "A value in the source data could not be converted to the "
            "expected data type in the sink, or the value exceeds the "
            "target column's size constraints."
        ),
        "fix_steps": [
            "Identify the problematic column and sample values",
            "Add explicit type casting in the source query",
            "Increase the target column size if truncation is the issue",
            "Handle NULL values with ISNULL/COALESCE before type conversion",
        ],
        "prevention": [
            "Add data quality checks before loading",
            "Use staging tables with permissive types, then validate",
            "Implement data profiling in the pipeline",
            "Log rejected rows to a dead-letter table for analysis",
        ],
    },
    {
        "pattern": r"quota|throttl|rate\s*limit|429|too\s*many\s*requests",
        "category": "throttling",
        "title": "Rate Limiting / Quota Exceeded",
        "root_cause": (
            "The pipeline exceeded the API rate limit or resource quota "
            "of the target service. Azure services have DTU, throughput, "
            "and API call limits."
        ),
        "fix_steps": [
            "Reduce the degree of parallelism (DIU for Copy, cores for DataFlow)",
            "Add wait activities between batches of API calls",
            "Check Azure resource quotas and scale up if needed",
            "Implement retry with exponential backoff",
        ],
        "prevention": [
            "Monitor DTU/throughput usage dashboards",
            "Use batch APIs instead of per-record calls",
            "Schedule pipelines to avoid peak usage times",
            "Implement circuit breaker patterns for external APIs",
        ],
    },
]


def debug_pipeline_error(
    error_message: str,
    pipeline_data: dict[str, Any] | None = None,
    activity_name: str | None = None,
) -> dict[str, Any]:
    """Auto-debug a pipeline error using rule-based detection and AI.

    Returns a structured debug report with root cause analysis,
    fix steps, and prevention recommendations.
    """
    logger.info("Debugging error: %s", error_message[:100])

    # Step 1: Rule-based error pattern matching
    matched_patterns = _match_error_patterns(error_message)

    # Step 2: Activity-level analysis
    activity_issues = _analyze_failing_activity(
        error_message, pipeline_data, activity_name
    )

    # Step 3: AI-powered deep analysis
    ai_analysis = _get_ai_debug_analysis(
        error_message, pipeline_data, activity_name
    )

    # Combine results
    debug_report = _build_debug_report(
        error_message, matched_patterns, activity_issues, ai_analysis
    )

    return debug_report


def _match_error_patterns(error_message: str) -> list[dict[str, Any]]:
    """Match error message against known error patterns."""
    matches: list[dict[str, Any]] = []
    error_lower = error_message.lower()

    for pattern_def in ERROR_PATTERNS:
        if re.search(pattern_def["pattern"], error_lower):
            matches.append(
                {
                    "category": pattern_def["category"],
                    "title": pattern_def["title"],
                    "root_cause": pattern_def["root_cause"],
                    "fix_steps": pattern_def["fix_steps"],
                    "prevention": pattern_def["prevention"],
                    "confidence": "high",
                }
            )

    return matches


def _analyze_failing_activity(
    error_message: str,
    pipeline_data: dict[str, Any] | None,
    activity_name: str | None,
) -> list[dict[str, Any]]:
    """Analyze the specific failing activity for common misconfigurations."""
    issues: list[dict[str, Any]] = []
    if not pipeline_data:
        return issues

    activities = pipeline_data.get("activities", [])
    target_activity = None
    if activity_name:
        for act in activities:
            if act.get("name") == activity_name:
                target_activity = act
                break

    if not target_activity and activities:
        # Try to find the activity from the error message
        for act in activities:
            if act["name"].lower() in error_message.lower():
                target_activity = act
                break

    if target_activity:
        policy = target_activity.get("policy", {})
        if not policy.get("retry") or policy.get("retry", 0) == 0:
            issues.append(
                {
                    "issue": "No retry policy configured",
                    "recommendation": (
                        "Add retry policy with at least 2 retries and "
                        "30-second intervals to handle transient failures."
                    ),
                }
            )
        if not policy.get("timeout"):
            issues.append(
                {
                    "issue": "No timeout configured",
                    "recommendation": (
                        "Set an explicit timeout to prevent the activity "
                        "from running indefinitely."
                    ),
                }
            )
        if (
            "Copy" in target_activity.get("type", "")
            and not target_activity.get("type_properties", {})
            .get("source", {})
            .get("sqlReaderQuery")
        ):
            issues.append(
                {
                    "issue": "Full table copy without query filter",
                    "recommendation": (
                        "Add a WHERE clause or use incremental loading "
                        "to reduce data volume and avoid timeouts."
                    ),
                }
            )

    return issues


def _get_ai_debug_analysis(
    error_message: str,
    pipeline_data: dict[str, Any] | None,
    activity_name: str | None,
) -> str:
    """Get AI-powered debug analysis."""
    system_prompt = (
        "You are an expert Azure Data Engineering debugger. Analyze the "
        "error and pipeline definition to identify the root cause. "
        "Structure your response as:\n\n"
        "## Root Cause\n<concise explanation>\n\n"
        "## Fix Steps\n1. <step>\n2. <step>\n\n"
        "## Prevention\n- <recommendation>\n\n"
        "Be specific, actionable, and reference Azure services by name."
    )

    user_content = f"Error Message: {error_message}"
    if activity_name:
        user_content += f"\nFailing Activity: {activity_name}"
    if pipeline_data:
        user_content += (
            f"\n\nPipeline:\n{json.dumps(pipeline_data, indent=2)[:3000]}"
        )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_content},
    ]

    return chat_completion(messages, temperature=0.3, max_tokens=2000)


def _build_debug_report(
    error_message: str,
    matched_patterns: list[dict[str, Any]],
    activity_issues: list[dict[str, Any]],
    ai_analysis: str,
) -> dict[str, Any]:
    """Build a comprehensive debug report."""
    # Determine primary root cause
    if matched_patterns:
        primary = matched_patterns[0]
        root_cause = primary["root_cause"]
        fix_steps = primary["fix_steps"]
        prevention = primary["prevention"]
        category = primary["category"]
        confidence = primary["confidence"]
    else:
        root_cause = "Could not automatically determine root cause."
        fix_steps = ["Review the full error log for more details"]
        prevention = ["Set up monitoring and alerting for pipeline failures"]
        category = "unknown"
        confidence = "low"

    return {
        "error_message": error_message,
        "category": category,
        "confidence": confidence,
        "root_cause": root_cause,
        "fix_steps": fix_steps,
        "prevention": prevention,
        "matched_patterns": [p["title"] for p in matched_patterns],
        "activity_issues": activity_issues,
        "ai_analysis": ai_analysis,
    }
