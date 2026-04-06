"""Pipeline schemas for request/response validation."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class PipelineCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    pipeline_type: str = Field(..., pattern="^(adf|synapse|logic_app)$")
    raw_json: dict[str, Any]


class PipelineResponse(BaseModel):
    id: str
    name: str
    pipeline_type: str
    raw_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}


class DAGNode(BaseModel):
    id: str
    label: str
    type: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class DAGEdge(BaseModel):
    source: str
    target: str
    label: str = ""


class DAGResponse(BaseModel):
    nodes: list[DAGNode]
    edges: list[DAGEdge]


class Issue(BaseModel):
    severity: str  # critical, warning, info
    category: str
    message: str
    location: str = ""
    suggestion: str = ""


class PipelineAnalysis(BaseModel):
    pipeline_id: str
    issues: list[Issue]
    summary: str
    score: int = Field(ge=0, le=100)


class Optimization(BaseModel):
    category: str
    description: str
    impact: str  # high, medium, low
    suggested_change: str
    explanation: str


class PipelineOptimization(BaseModel):
    pipeline_id: str
    optimizations: list[Optimization]
    estimated_improvement: str
    cost_analysis: str = ""


class CompareRequest(BaseModel):
    pipeline_id_a: str
    pipeline_id_b: str


class Difference(BaseModel):
    path: str
    type: str  # added, removed, modified
    old_value: Any = None
    new_value: Any = None


class CompareResponse(BaseModel):
    pipeline_a: str
    pipeline_b: str
    differences: list[Difference]
    summary: str


class ExportResponse(BaseModel):
    pipeline_id: str
    optimized_json: dict[str, Any]
    changes_applied: list[str]


# --- Debug schemas ---


class DebugRequest(BaseModel):
    error_message: str = Field(..., min_length=1)
    activity_name: str | None = None
    pipeline_id: str | None = None


class DebugResponse(BaseModel):
    error_message: str
    category: str
    confidence: str
    root_cause: str
    fix_steps: list[str]
    prevention: list[str]
    matched_patterns: list[str]
    activity_issues: list[dict[str, Any]]
    ai_analysis: str


# --- Cost analysis schemas ---


class CostBreakdown(BaseModel):
    total_monthly: float
    breakdown: dict[str, float]
    assumptions: dict[str, Any]


class CostRecommendation(BaseModel):
    title: str
    impact: str
    estimated_savings: str
    description: str
    activities_affected: list[str] = Field(default_factory=list)


class TierAdvice(BaseModel):
    service: str
    recommendation: str


class CostAnalysisResponse(BaseModel):
    pipeline_id: str
    pipeline_type: str
    current_estimate: CostBreakdown
    optimized_estimate: CostBreakdown
    potential_savings_percent: float
    recommendations: list[CostRecommendation]
    tier_advice: list[TierAdvice]


# --- Performance analysis schemas ---


class PerformanceAnalysisRequest(BaseModel):
    code: str = Field(..., min_length=1)
    language: str = Field(default="sql", pattern="^(sql|pyspark)$")


class PerformanceIssueLocation(BaseModel):
    line: int
    snippet: str


class PerformanceIssue(BaseModel):
    name: str
    severity: str
    description: str
    recommendation: str
    impact: str
    occurrences: int
    locations: list[PerformanceIssueLocation]


class PerformanceAnalysisResponse(BaseModel):
    language: str
    issues: list[PerformanceIssue]
    metrics: dict[str, Any]
    score: int = Field(ge=0, le=100)
    ai_suggestions: str
    summary: str
