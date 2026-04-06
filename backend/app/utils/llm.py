"""LLM utility for interacting with OpenAI API."""

from __future__ import annotations

import json
import logging
from typing import Any

from openai import OpenAI

from app.config import OPENAI_API_KEY, OPENAI_MODEL

logger = logging.getLogger(__name__)

_client: OpenAI | None = None


def _get_client() -> OpenAI | None:
    global _client
    if _client is None and OPENAI_API_KEY:
        _client = OpenAI(api_key=OPENAI_API_KEY)
    return _client


def chat_completion(
    messages: list[dict[str, str]],
    temperature: float = 0.3,
    max_tokens: int = 2000,
) -> str:
    """Send a chat completion request to OpenAI."""
    client = _get_client()
    if client is None:
        return _fallback_response(messages)

    try:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content or ""
    except Exception:
        logger.exception("OpenAI API call failed")
        return _fallback_response(messages)


def _fallback_response(messages: list[dict[str, str]]) -> str:
    """Provide a helpful fallback when OpenAI is not available."""
    last_message = messages[-1]["content"] if messages else ""

    if "analyze" in last_message.lower() or "issue" in last_message.lower():
        return json.dumps(
            {
                "summary": "Analysis completed using built-in rules (LLM unavailable)",
                "issues": [
                    {
                        "severity": "info",
                        "category": "configuration",
                        "message": "Configure OPENAI_API_KEY for AI-powered analysis",
                        "suggestion": "Set OPENAI_API_KEY in your .env file",
                    }
                ],
                "score": 70,
            }
        )

    if "optimize" in last_message.lower():
        return json.dumps(
            {
                "optimizations": [
                    {
                        "category": "general",
                        "description": "Enable AI-powered optimization",
                        "impact": "high",
                        "suggested_change": "Configure OPENAI_API_KEY",
                        "explanation": "AI-powered optimization requires an API key",
                    }
                ],
                "estimated_improvement": "Configure LLM for detailed estimates",
            }
        )

    if "sql" in last_message.lower() or "pyspark" in last_message.lower():
        return "-- Configure OPENAI_API_KEY for AI-powered code generation\nSELECT * FROM your_table LIMIT 10;"

    return (
        "I'm the Data Engineering Copilot. I can help analyze and optimize "
        "your data pipelines. For full AI-powered features, please configure "
        "your OPENAI_API_KEY in the .env file."
    )


def structured_completion(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.3,
) -> dict[str, Any]:
    """Get a structured JSON response from the LLM."""
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    raw = chat_completion(messages, temperature=temperature)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"raw_response": raw}
