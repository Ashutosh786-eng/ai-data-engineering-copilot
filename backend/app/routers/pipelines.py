"""Pipeline management endpoints."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.pipeline import Pipeline
from app.schemas.pipeline import (
    CostAnalysisResponse,
    DAGResponse,
    DebugRequest,
    DebugResponse,
    ExportResponse,
    PipelineAnalysis,
    PipelineCreate,
    PipelineOptimization,
    PipelineResponse,
)
from app.services.analyzer import analyze_pipeline
from app.services.cost_analyzer import analyze_costs
from app.services.dag import build_dag
from app.services.debugger import debug_pipeline_error
from app.services.export import export_optimized_pipeline
from app.services.optimizer import optimize_pipeline
from app.services.parser import parse_pipeline

router = APIRouter(prefix="/api/pipelines", tags=["pipelines"])


@router.post("", response_model=PipelineResponse, status_code=201)
def upload_pipeline(
    payload: PipelineCreate, db: Session = Depends(get_db)
) -> Pipeline:
    """Upload and parse a pipeline JSON definition."""
    parsed = parse_pipeline(payload.raw_json, payload.pipeline_type)

    pipeline = Pipeline(
        name=payload.name,
        pipeline_type=payload.pipeline_type,
        raw_json=json.dumps(payload.raw_json),
        parsed_data=json.dumps(parsed),
    )
    db.add(pipeline)
    db.commit()
    db.refresh(pipeline)

    pipeline.raw_json = json.loads(pipeline.raw_json)
    return pipeline


@router.get("", response_model=list[PipelineResponse])
def list_pipelines(db: Session = Depends(get_db)) -> list[Pipeline]:
    """List all uploaded pipelines."""
    pipelines = db.query(Pipeline).order_by(Pipeline.created_at.desc()).all()
    for p in pipelines:
        p.raw_json = json.loads(p.raw_json)
    return pipelines


@router.get("/{pipeline_id}", response_model=PipelineResponse)
def get_pipeline(
    pipeline_id: str, db: Session = Depends(get_db)
) -> Pipeline:
    """Get a specific pipeline by ID."""
    pipeline = db.query(Pipeline).filter(Pipeline.id == pipeline_id).first()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    pipeline.raw_json = json.loads(pipeline.raw_json)
    return pipeline


@router.delete("/{pipeline_id}", status_code=204, response_class=Response)
def delete_pipeline(
    pipeline_id: str, db: Session = Depends(get_db)
) -> Response:
    """Delete a pipeline."""
    pipeline = db.query(Pipeline).filter(Pipeline.id == pipeline_id).first()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    db.delete(pipeline)
    db.commit()
    return Response(status_code=204)


@router.get("/{pipeline_id}/dag", response_model=DAGResponse)
def get_pipeline_dag(
    pipeline_id: str, db: Session = Depends(get_db)
) -> dict:
    """Get the DAG visualization data for a pipeline."""
    pipeline = db.query(Pipeline).filter(Pipeline.id == pipeline_id).first()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    parsed = json.loads(pipeline.parsed_data)
    return build_dag(parsed)


@router.get("/{pipeline_id}/analyze", response_model=PipelineAnalysis)
def analyze(
    pipeline_id: str, db: Session = Depends(get_db)
) -> dict:
    """Analyze a pipeline for inefficiencies."""
    pipeline = db.query(Pipeline).filter(Pipeline.id == pipeline_id).first()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    parsed = json.loads(pipeline.parsed_data)
    result = analyze_pipeline(parsed)
    result["pipeline_id"] = pipeline_id

    pipeline.analysis_result = json.dumps(result)
    db.commit()

    return result


@router.get("/{pipeline_id}/optimize", response_model=PipelineOptimization)
def optimize(
    pipeline_id: str, db: Session = Depends(get_db)
) -> dict:
    """Get optimization suggestions for a pipeline."""
    pipeline = db.query(Pipeline).filter(Pipeline.id == pipeline_id).first()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    parsed = json.loads(pipeline.parsed_data)
    analysis = (
        json.loads(pipeline.analysis_result)
        if pipeline.analysis_result
        else None
    )

    result = optimize_pipeline(parsed, analysis)
    result["pipeline_id"] = pipeline_id

    pipeline.optimization_result = json.dumps(result)
    db.commit()

    return result


@router.get("/{pipeline_id}/export", response_model=ExportResponse)
def export_pipeline(
    pipeline_id: str, db: Session = Depends(get_db)
) -> dict:
    """Export an optimized version of the pipeline."""
    pipeline = db.query(Pipeline).filter(Pipeline.id == pipeline_id).first()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    raw = json.loads(pipeline.raw_json)
    optimizations = (
        json.loads(pipeline.optimization_result)
        if pipeline.optimization_result
        else {}
    )

    result = export_optimized_pipeline(raw, optimizations)
    result["pipeline_id"] = pipeline_id

    return result


@router.get("/{pipeline_id}/costs", response_model=CostAnalysisResponse)
def get_cost_analysis(
    pipeline_id: str, db: Session = Depends(get_db)
) -> dict:
    """Get cost optimization analysis for a pipeline."""
    pipeline = db.query(Pipeline).filter(Pipeline.id == pipeline_id).first()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    parsed = json.loads(pipeline.parsed_data)
    optimization_data = (
        json.loads(pipeline.optimization_result)
        if pipeline.optimization_result
        else None
    )

    result = analyze_costs(parsed, optimization_data)
    result["pipeline_id"] = pipeline_id
    return result


@router.post("/{pipeline_id}/debug", response_model=DebugResponse)
def debug_pipeline(
    pipeline_id: str,
    payload: DebugRequest,
    db: Session = Depends(get_db),
) -> dict:
    """Auto-debug a pipeline error."""
    pipeline = db.query(Pipeline).filter(Pipeline.id == pipeline_id).first()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    parsed = json.loads(pipeline.parsed_data)
    result = debug_pipeline_error(
        error_message=payload.error_message,
        pipeline_data=parsed,
        activity_name=payload.activity_name,
    )
    return result
