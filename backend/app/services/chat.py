"""Chat service for pipeline Q&A."""

from __future__ import annotations

import json
from typing import Any

from app.utils.llm import chat_completion


def get_chat_response(
    messages: list[dict[str, str]],
    pipeline_data: dict[str, Any] | None = None,
    analysis_data: dict[str, Any] | None = None,
) -> str:
    """Generate a chat response about the pipeline."""
    system_prompt = _build_chat_system_prompt(pipeline_data, analysis_data)

    full_messages = [{"role": "system", "content": system_prompt}]
    full_messages.extend(messages)

    return chat_completion(full_messages, temperature=0.5, max_tokens=2000)


def get_debug_response(
    error_message: str,
    pipeline_data: dict[str, Any] | None = None,
) -> str:
    """Auto-debug a failing pipeline."""
    system_prompt = (
        "You are a data engineering debugging expert. Analyze the error "
        "message and pipeline definition to identify the root cause and "
        "provide a fix. Structure your response as:\n\n"
        "## Root Cause\n<explanation>\n\n"
        "## Fix\n<step-by-step fix>\n\n"
        "## Prevention\n<how to prevent this in the future>\n"
    )

    user_message = f"Error: {error_message}"
    if pipeline_data:
        user_message += (
            f"\n\nPipeline definition:\n{json.dumps(pipeline_data, indent=2)[:3000]}"
        )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message},
    ]

    return chat_completion(messages, temperature=0.3, max_tokens=2000)


def _build_chat_system_prompt(
    pipeline_data: dict[str, Any] | None = None,
    analysis_data: dict[str, Any] | None = None,
) -> str:
    """Build the system prompt for chat interactions."""
    prompt = (
        "You are an expert Data Engineering Copilot. You help data engineers "
        "understand, optimize, and debug their data pipelines. You have deep "
        "knowledge of:\n"
        "- Azure Data Factory (ADF)\n"
        "- Azure Synapse Analytics\n"
        "- Azure Logic Apps\n"
        "- SQL Server and Azure SQL\n"
        "- PySpark and Databricks\n"
        "- Data warehouse design patterns\n"
        "- ETL/ELT best practices\n"
        "- Microsoft Dataverse\n\n"
        "Provide clear, actionable answers. Use code examples when helpful. "
        "Reference specific parts of the pipeline when discussing issues.\n"
    )

    if pipeline_data:
        prompt += (
            f"\nThe user has loaded this pipeline:\n"
            f"{json.dumps(pipeline_data, indent=2)[:3000]}\n"
        )

    if analysis_data:
        prompt += (
            f"\nPipeline analysis results:\n"
            f"{json.dumps(analysis_data, indent=2)[:2000]}\n"
        )

    return prompt
