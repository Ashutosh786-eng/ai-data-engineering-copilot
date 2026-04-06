"""Pipeline comparison endpoints."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.pipeline import Pipeline
from app.schemas.pipeline import CompareRequest, CompareResponse
from app.services.compare import compare_pipelines

router = APIRouter(prefix="/api/compare", tags=["compare"])


@router.post("", response_model=CompareResponse)
def compare(
    payload: CompareRequest, db: Session = Depends(get_db)
) -> dict:
    """Compare two pipeline versions and highlight differences."""
    pipeline_a = (
        db.query(Pipeline)
        .filter(Pipeline.id == payload.pipeline_id_a)
        .first()
    )
    pipeline_b = (
        db.query(Pipeline)
        .filter(Pipeline.id == payload.pipeline_id_b)
        .first()
    )

    if not pipeline_a:
        raise HTTPException(
            status_code=404,
            detail=f"Pipeline A not found: {payload.pipeline_id_a}",
        )
    if not pipeline_b:
        raise HTTPException(
            status_code=404,
            detail=f"Pipeline B not found: {payload.pipeline_id_b}",
        )

    parsed_a = json.loads(pipeline_a.parsed_data)
    parsed_b = json.loads(pipeline_b.parsed_data)

    return compare_pipelines(parsed_a, parsed_b)
