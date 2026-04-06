"""Advanced analysis endpoints: performance analysis, standalone debug."""

from __future__ import annotations

from fastapi import APIRouter

from app.schemas.pipeline import (
    DebugRequest,
    DebugResponse,
    PerformanceAnalysisRequest,
    PerformanceAnalysisResponse,
)
from app.services.debugger import debug_pipeline_error
from app.services.performance_analyzer import analyze_query_performance

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


@router.post("/performance", response_model=PerformanceAnalysisResponse)
def analyze_performance(payload: PerformanceAnalysisRequest) -> dict:
    """Analyze SQL or PySpark code for performance issues."""
    return analyze_query_performance(
        code=payload.code,
        language=payload.language,
    )


@router.post("/debug", response_model=DebugResponse)
def debug_error(payload: DebugRequest) -> dict:
    """Debug a pipeline error without requiring a stored pipeline."""
    return debug_pipeline_error(
        error_message=payload.error_message,
        activity_name=payload.activity_name,
    )
