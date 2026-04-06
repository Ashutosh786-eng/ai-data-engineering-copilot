"""Code generation endpoints."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.pipeline import Pipeline
from app.schemas.codegen import CodeGenRequest, CodeGenResponse
from app.services.codegen import generate_code

router = APIRouter(prefix="/api/codegen", tags=["codegen"])


@router.post("", response_model=CodeGenResponse)
def generate(
    payload: CodeGenRequest, db: Session = Depends(get_db)
) -> dict:
    """Generate SQL or PySpark code based on user input."""
    pipeline_data = None
    if payload.pipeline_id:
        pipeline = (
            db.query(Pipeline)
            .filter(Pipeline.id == payload.pipeline_id)
            .first()
        )
        if pipeline and pipeline.parsed_data:
            pipeline_data = json.loads(pipeline.parsed_data)

    return generate_code(
        prompt=payload.prompt,
        language=payload.language,
        context=payload.context,
        pipeline_data=pipeline_data,
    )
