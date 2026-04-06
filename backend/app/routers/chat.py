"""Chat endpoints for pipeline Q&A."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.chat import ChatMessage, ChatSession
from app.models.pipeline import Pipeline
from app.schemas.chat import (
    ChatMessageCreate,
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionResponse,
)
from app.services.chat import get_chat_response, get_debug_response

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/sessions", response_model=ChatSessionResponse, status_code=201)
def create_session(
    payload: ChatSessionCreate, db: Session = Depends(get_db)
) -> ChatSession:
    """Create a new chat session."""
    session = ChatSession(
        pipeline_id=payload.pipeline_id,
        title=payload.title,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.get("/sessions", response_model=list[ChatSessionResponse])
def list_sessions(db: Session = Depends(get_db)) -> list[ChatSession]:
    """List all chat sessions."""
    return (
        db.query(ChatSession)
        .order_by(ChatSession.created_at.desc())
        .all()
    )


@router.get(
    "/sessions/{session_id}/messages",
    response_model=list[ChatMessageResponse],
)
def get_messages(
    session_id: str, db: Session = Depends(get_db)
) -> list[ChatMessage]:
    """Get all messages in a chat session."""
    session = (
        db.query(ChatSession).filter(ChatSession.id == session_id).first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    return (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )


@router.post(
    "/sessions/{session_id}/messages",
    response_model=ChatMessageResponse,
    status_code=201,
)
def send_message(
    session_id: str,
    payload: ChatMessageCreate,
    db: Session = Depends(get_db),
) -> ChatMessage:
    """Send a message and get a response from the copilot."""
    session = (
        db.query(ChatSession).filter(ChatSession.id == session_id).first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Save user message
    user_msg = ChatMessage(
        session_id=session_id,
        role="user",
        content=payload.content,
    )
    db.add(user_msg)
    db.commit()

    # Get pipeline context if available
    pipeline_data = None
    analysis_data = None
    if session.pipeline_id:
        pipeline = (
            db.query(Pipeline)
            .filter(Pipeline.id == session.pipeline_id)
            .first()
        )
        if pipeline:
            if pipeline.parsed_data:
                pipeline_data = json.loads(pipeline.parsed_data)
            if pipeline.analysis_result:
                analysis_data = json.loads(pipeline.analysis_result)

    # Build message history
    history = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    messages = [{"role": m.role, "content": m.content} for m in history]

    # Get response
    response_text = get_chat_response(messages, pipeline_data, analysis_data)

    # Save assistant message
    assistant_msg = ChatMessage(
        session_id=session_id,
        role="assistant",
        content=response_text,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return assistant_msg


@router.post("/debug", response_model=ChatMessageResponse, status_code=200)
def debug_pipeline(
    payload: ChatMessageCreate,
    pipeline_id: str | None = None,
    db: Session = Depends(get_db),
) -> dict:
    """Auto-debug a failing pipeline."""
    pipeline_data = None
    if pipeline_id:
        pipeline = (
            db.query(Pipeline)
            .filter(Pipeline.id == pipeline_id)
            .first()
        )
        if pipeline and pipeline.parsed_data:
            pipeline_data = json.loads(pipeline.parsed_data)

    response = get_debug_response(payload.content, pipeline_data)

    return {
        "id": "debug",
        "session_id": "debug",
        "role": "assistant",
        "content": response,
        "created_at": None,
    }
