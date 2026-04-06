"""Code generation service for SQL and PySpark."""

from __future__ import annotations

import json
from typing import Any

from app.utils.llm import chat_completion


def generate_code(
    prompt: str,
    language: str = "sql",
    context: str = "",
    pipeline_data: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Generate SQL or PySpark code based on user input."""
    system_prompt = _build_system_prompt(language, pipeline_data)
    user_message = prompt
    if context:
        user_message = f"Context: {context}\n\nRequest: {prompt}"

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message},
    ]

    response = chat_completion(messages, temperature=0.2, max_tokens=3000)

    code, explanation = _parse_code_response(response, language)

    return {
        "code": code,
        "language": language,
        "explanation": explanation,
    }


def _build_system_prompt(
    language: str,
    pipeline_data: dict[str, Any] | None = None,
) -> str:
    """Build the system prompt for code generation."""
    if language == "sql":
        base = (
            "You are an expert SQL developer specializing in Azure Synapse "
            "Analytics, Azure SQL, and data warehousing. Generate optimized "
            "SQL code based on the user's request. Follow these guidelines:\n"
            "- Use CTEs for complex queries\n"
            "- Add appropriate indexes suggestions as comments\n"
            "- Include error handling where appropriate\n"
            "- Optimize for performance on large datasets\n"
            "- Use Azure Synapse SQL syntax when relevant\n"
        )
    else:
        base = (
            "You are an expert PySpark developer specializing in Azure "
            "Synapse and Databricks. Generate optimized PySpark code based "
            "on the user's request. Follow these guidelines:\n"
            "- Use DataFrame API over RDD where possible\n"
            "- Include proper error handling\n"
            "- Add type hints and docstrings\n"
            "- Optimize for large-scale data processing\n"
            "- Use broadcast joins for small tables\n"
        )

    base += (
        "\nReturn your response in this format:\n"
        "```code\n<your code here>\n```\n"
        "EXPLANATION: <brief explanation of the code>\n"
    )

    if pipeline_data:
        base += (
            f"\nPipeline context:\n"
            f"{json.dumps(pipeline_data, indent=2)[:2000]}\n"
        )

    return base


def _parse_code_response(
    response: str, language: str
) -> tuple[str, str]:
    """Parse the LLM response into code and explanation."""
    code = response
    explanation = ""

    if "```" in response:
        parts = response.split("```")
        for i, part in enumerate(parts):
            if i % 2 == 1:
                lines = part.strip().split("\n")
                if lines and lines[0].lower() in (
                    "sql",
                    "python",
                    "pyspark",
                    "code",
                    language,
                ):
                    code = "\n".join(lines[1:])
                else:
                    code = part.strip()
                break

    if "EXPLANATION:" in response:
        explanation = response.split("EXPLANATION:")[-1].strip()
    elif "explanation:" in response.lower():
        for line in response.split("\n"):
            if line.lower().startswith("explanation:"):
                explanation = line.split(":", 1)[-1].strip()
                break

    if not explanation:
        explanation = f"Generated {language.upper()} code based on your request."

    return code.strip(), explanation
