"""Pipeline database models."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, String, Text

from app.database import Base


class Pipeline(Base):
    __tablename__ = "pipelines"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    pipeline_type = Column(String(50), nullable=False)  # adf, synapse, logic_app
    raw_json = Column(Text, nullable=False)
    parsed_data = Column(Text, nullable=True)
    analysis_result = Column(Text, nullable=True)
    optimization_result = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
