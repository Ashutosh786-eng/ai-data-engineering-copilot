"""Code generation schemas."""

from pydantic import BaseModel, Field


class CodeGenRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    language: str = Field(default="sql", pattern="^(sql|pyspark)$")
    context: str = ""
    pipeline_id: str | None = None


class CodeGenResponse(BaseModel):
    code: str
    language: str
    explanation: str
