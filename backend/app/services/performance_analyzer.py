"""Query performance analyzer for SQL and PySpark code."""

from __future__ import annotations

import logging
import re
from typing import Any

from app.utils.llm import chat_completion

logger = logging.getLogger(__name__)

# SQL anti-patterns
SQL_ANTI_PATTERNS: list[dict[str, Any]] = [
    {
        "pattern": r"SELECT\s+\*",
        "name": "SELECT * usage",
        "severity": "warning",
        "description": "Using SELECT * retrieves all columns, increasing I/O and network transfer.",
        "recommendation": "Specify only the columns you need to reduce data transfer and improve query performance.",
        "impact": "medium",
    },
    {
        "pattern": r"(?i)(?:WHERE|AND|OR)\s+\w+\s*(?:!=|<>)\s*",
        "name": "Inequality filter in WHERE clause",
        "severity": "info",
        "description": "Inequality predicates (!=, <>) prevent index seeks and force scans.",
        "recommendation": "Where possible, restructure the query to use equality predicates or IN clauses.",
        "impact": "low",
    },
    {
        "pattern": r"(?i)LIKE\s+'%[^']+",
        "name": "Leading wildcard in LIKE",
        "severity": "warning",
        "description": "LIKE patterns starting with '%' prevent index usage, causing full table scans.",
        "recommendation": "Use full-text search indexes or restructure the query to avoid leading wildcards.",
        "impact": "high",
    },
    {
        "pattern": r"(?i)(?:CONVERT|CAST|ISNULL|COALESCE)\s*\([^)]*\)\s*(?:=|<|>|IN)",
        "name": "Function on indexed column in WHERE",
        "severity": "warning",
        "description": "Applying functions to columns in WHERE clauses prevents index usage.",
        "recommendation": "Move the function to the comparison value side, or use computed columns with indexes.",
        "impact": "high",
    },
    {
        "pattern": r"(?i)SELECT\s+DISTINCT",
        "name": "DISTINCT usage",
        "severity": "info",
        "description": "DISTINCT can be expensive as it requires sorting or hashing all result rows.",
        "recommendation": "Ensure DISTINCT is necessary. Often it masks a JOIN issue that produces duplicates.",
        "impact": "medium",
    },
    {
        "pattern": r"(?i)ORDER\s+BY[^;]*(?:NEWID|RAND)\s*\(\)",
        "name": "Random ordering",
        "severity": "warning",
        "description": "ORDER BY NEWID()/RAND() forces computation for every row and prevents index use.",
        "recommendation": "Use TABLESAMPLE for random sampling, or pre-compute random keys.",
        "impact": "high",
    },
    {
        "pattern": r"(?i)CURSOR\s+",
        "name": "Cursor usage",
        "severity": "critical",
        "description": "Cursors process rows one-by-one, which is extremely slow for large datasets.",
        "recommendation": "Replace cursors with set-based operations using JOINs, CTEs, or window functions.",
        "impact": "high",
    },
    {
        "pattern": r"(?i)(?:CROSS\s+JOIN|,\s*\w+\s+WHERE)",
        "name": "Cross join / Cartesian product",
        "severity": "critical",
        "description": "Cross joins produce a Cartesian product, which can explode result set size.",
        "recommendation": "Add proper JOIN conditions. Use INNER/LEFT JOIN with ON clauses instead.",
        "impact": "high",
    },
    {
        "pattern": r"(?i)NOT\s+IN\s*\(\s*SELECT",
        "name": "NOT IN with subquery",
        "severity": "warning",
        "description": "NOT IN with subqueries can produce unexpected results with NULLs and is often slower than alternatives.",
        "recommendation": "Use NOT EXISTS or LEFT JOIN ... WHERE IS NULL for better performance and NULL handling.",
        "impact": "medium",
    },
    {
        "pattern": r"(?i)SELECT[^;]+(?:UNION\s+ALL|UNION)\s+SELECT",
        "name": "UNION without UNION ALL",
        "severity": "info",
        "description": "UNION removes duplicates (requiring a sort), while UNION ALL preserves all rows.",
        "recommendation": "Use UNION ALL if duplicates are acceptable to avoid the sort operation.",
        "impact": "medium",
    },
]

# PySpark anti-patterns
PYSPARK_ANTI_PATTERNS: list[dict[str, Any]] = [
    {
        "pattern": r"\.collect\(\)",
        "name": "collect() on large DataFrame",
        "severity": "critical",
        "description": "collect() pulls all data to the driver, causing OOM errors for large datasets.",
        "recommendation": "Use .take(n), .head(n), or .limit(n) for sampling. Keep transformations distributed.",
        "impact": "high",
    },
    {
        "pattern": r"\.toPandas\(\)",
        "name": "toPandas() conversion",
        "severity": "warning",
        "description": "toPandas() materializes the entire DataFrame on the driver node.",
        "recommendation": "Use spark-native operations or enable Arrow optimization with spark.sql.execution.arrow.pyspark.enabled.",
        "impact": "high",
    },
    {
        "pattern": r"\.count\(\)",
        "name": "Unnecessary count() call",
        "severity": "info",
        "description": "count() triggers a full scan of the DataFrame. If used only for null checks, it's wasteful.",
        "recommendation": "Use .isEmpty() (Spark 3.3+), .head(1), or .limit(1).count() for existence checks.",
        "impact": "medium",
    },
    {
        "pattern": r"for\s+\w+\s+in\s+\w+\.collect\(\)",
        "name": "Looping over collected DataFrame",
        "severity": "critical",
        "description": "Iterating over collected rows defeats Spark's distributed processing model.",
        "recommendation": "Use DataFrame transformations (.map, .foreach, .foreachPartition) for row-level operations.",
        "impact": "high",
    },
    {
        "pattern": r"\.repartition\(\s*1\s*\)",
        "name": "Repartition to 1 partition",
        "severity": "warning",
        "description": "Repartitioning to 1 forces all data to a single executor, creating a bottleneck.",
        "recommendation": "Use .coalesce() for reducing partitions, and keep partition count appropriate for data size.",
        "impact": "high",
    },
    {
        "pattern": r"\.cache\(\)",
        "name": "Excessive caching",
        "severity": "info",
        "description": "Caching large DataFrames consumes executor memory and may cause spilling.",
        "recommendation": "Only cache DataFrames that are reused multiple times. Use .persist(StorageLevel.DISK_ONLY) for large datasets.",
        "impact": "medium",
    },
    {
        "pattern": r"\.withColumn\(",
        "name": "Chained withColumn calls",
        "severity": "info",
        "description": "Many chained withColumn() calls create deep logical plans, slowing Catalyst optimizer.",
        "recommendation": "Use .select() with multiple column expressions for better optimizer performance.",
        "impact": "medium",
    },
    {
        "pattern": r"udf\s*\(",
        "name": "Python UDF usage",
        "severity": "warning",
        "description": "Python UDFs require serialization between JVM and Python, causing significant overhead.",
        "recommendation": "Use built-in Spark SQL functions or Pandas UDFs (vectorized) for better performance.",
        "impact": "high",
    },
    {
        "pattern": r"spark\.read.*(?:\.csv|\.json)\(",
        "name": "Reading CSV/JSON without schema",
        "severity": "info",
        "description": "Schema inference requires an extra pass over the data.",
        "recommendation": "Define explicit schemas with StructType for faster reads and type safety.",
        "impact": "low",
    },
]


def analyze_query_performance(
    code: str,
    language: str = "sql",
) -> dict[str, Any]:
    """Analyze query/code for performance issues and anti-patterns.

    Args:
        code: The SQL or PySpark code to analyze.
        language: Either 'sql' or 'pyspark'.

    Returns:
        Performance analysis report with issues, score, and recommendations.
    """
    logger.info("Analyzing %s code performance (%d chars)", language, len(code))

    issues = _detect_anti_patterns(code, language)
    metrics = _analyze_complexity(code, language)
    ai_suggestions = _get_ai_performance_suggestions(code, language)

    score = _calculate_performance_score(issues, metrics)

    return {
        "language": language,
        "issues": issues,
        "metrics": metrics,
        "score": score,
        "ai_suggestions": ai_suggestions,
        "summary": _generate_summary(issues, score, language),
    }


def _detect_anti_patterns(
    code: str, language: str
) -> list[dict[str, Any]]:
    """Detect anti-patterns in the code."""
    patterns = SQL_ANTI_PATTERNS if language == "sql" else PYSPARK_ANTI_PATTERNS
    issues: list[dict[str, Any]] = []

    for anti in patterns:
        matches = list(re.finditer(anti["pattern"], code, re.IGNORECASE | re.MULTILINE))
        if matches:
            locations = []
            for m in matches:
                line_num = code[:m.start()].count("\n") + 1
                locations.append({
                    "line": line_num,
                    "snippet": m.group(0)[:80],
                })

            issues.append({
                "name": anti["name"],
                "severity": anti["severity"],
                "description": anti["description"],
                "recommendation": anti["recommendation"],
                "impact": anti["impact"],
                "occurrences": len(matches),
                "locations": locations,
            })

    return issues


def _analyze_complexity(code: str, language: str) -> dict[str, Any]:
    """Analyze code complexity metrics."""
    lines = code.strip().split("\n")
    line_count = len(lines)

    if language == "sql":
        join_count = len(re.findall(r"(?i)\bJOIN\b", code))
        subquery_count = len(re.findall(r"(?i)\(\s*SELECT\b", code))
        cte_count = len(re.findall(r"(?i)\bWITH\b\s+\w+\s+AS\b", code))
        union_count = len(re.findall(r"(?i)\bUNION\b", code))
        where_conditions = len(re.findall(r"(?i)\b(?:AND|OR)\b", code))

        complexity = "low"
        if join_count > 5 or subquery_count > 3:
            complexity = "high"
        elif join_count > 2 or subquery_count > 1:
            complexity = "medium"

        return {
            "line_count": line_count,
            "join_count": join_count,
            "subquery_count": subquery_count,
            "cte_count": cte_count,
            "union_count": union_count,
            "where_conditions": where_conditions,
            "complexity": complexity,
        }
    else:
        transformation_count = len(re.findall(
            r"\.(filter|where|select|groupBy|agg|join|orderBy|withColumn|map|flatMap)\(",
            code,
        ))
        action_count = len(re.findall(
            r"\.(collect|count|show|write|save|foreach|take|first|head)\(",
            code,
        ))
        shuffle_count = len(re.findall(
            r"\.(groupBy|join|repartition|distinct|union|intersect|except)\(",
            code,
        ))

        complexity = "low"
        if transformation_count > 10 or shuffle_count > 4:
            complexity = "high"
        elif transformation_count > 5 or shuffle_count > 2:
            complexity = "medium"

        return {
            "line_count": line_count,
            "transformation_count": transformation_count,
            "action_count": action_count,
            "shuffle_operations": shuffle_count,
            "complexity": complexity,
        }


def _get_ai_performance_suggestions(code: str, language: str) -> str:
    """Get AI-powered performance suggestions."""
    lang_label = "SQL" if language == "sql" else "PySpark"
    system_prompt = (
        f"You are an expert {lang_label} performance tuner. Analyze the "
        f"provided {lang_label} code and give actionable optimization advice. "
        "Focus on:\n"
        "1. Query execution plan improvements\n"
        "2. Index recommendations (SQL) or partitioning strategy (PySpark)\n"
        "3. Rewrite suggestions for better performance\n\n"
        "Keep your response concise and structured with bullet points."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Analyze this {lang_label} code:\n\n```\n{code[:4000]}\n```"},
    ]

    return chat_completion(messages, temperature=0.3, max_tokens=1500)


def _calculate_performance_score(
    issues: list[dict[str, Any]], metrics: dict[str, Any]
) -> int:
    """Calculate a performance score from 0-100."""
    score = 100

    severity_penalties = {"critical": 20, "warning": 10, "info": 3}
    for issue in issues:
        penalty = severity_penalties.get(issue["severity"], 5)
        score -= penalty * min(issue["occurrences"], 3)

    complexity = metrics.get("complexity", "low")
    if complexity == "high":
        score -= 10
    elif complexity == "medium":
        score -= 5

    return max(0, min(100, score))


def _generate_summary(
    issues: list[dict[str, Any]], score: int, language: str
) -> str:
    """Generate a human-readable summary."""
    lang_label = "SQL" if language == "sql" else "PySpark"

    if not issues:
        return f"No performance issues detected in the {lang_label} code. Score: {score}/100."

    critical = sum(1 for i in issues if i["severity"] == "critical")
    warnings = sum(1 for i in issues if i["severity"] == "warning")
    info = sum(1 for i in issues if i["severity"] == "info")

    parts = []
    if critical:
        parts.append(f"{critical} critical")
    if warnings:
        parts.append(f"{warnings} warning{'s' if warnings > 1 else ''}")
    if info:
        parts.append(f"{info} informational")

    return (
        f"Found {', '.join(parts)} issue{'s' if len(issues) > 1 else ''} "
        f"in the {lang_label} code. Performance score: {score}/100."
    )
