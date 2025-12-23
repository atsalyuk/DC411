"""Chat API endpoints."""

import logging
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from dc411.db.session import get_db
from dc411.models.conversation import (
    ChatRequest,
    ChatResponse,
    Citation,
    SuggestedAction,
)
from dc411.services.reasoner import Reasoner

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Send a message and get a grounded response about DC government services.

    The response includes:
    - Answer grounded in official DC sources
    - Citations with source URLs
    - Suggested next actions
    - Confidence level
    """
    try:
        reasoner = Reasoner(db)
        response = await reasoner.process_query(
            query=request.message,
            conversation_id=request.conversation_id,
        )
        return response
    except Exception as e:
        logger.exception(f"Error processing chat request: {e}")
        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing your request. Please try again.",
        )


@router.post("/simple")
async def simple_chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Simplified chat endpoint for testing without full RAG pipeline.
    Uses LLM directly with basic agency context.
    """
    from dc411.llm.cerebras import CerebrasClient
    from dc411.llm.prompts import SYSTEM_PROMPT
    from dc411.services.retriever import Retriever

    try:
        # Get relevant context
        retriever = Retriever(db)
        context = await retriever.retrieve(request.message)

        # Format context for prompt
        context_text = retriever.format_context(context)

        # Call LLM
        client = CerebrasClient()
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT.format(retrieved_context=context_text)},
            {"role": "user", "content": request.message},
        ]

        answer = await client.complete(messages)

        return ChatResponse(
            conversation_id=request.conversation_id or str(uuid4()),
            message_id=str(uuid4()),
            answer=answer,
            citations=[
                Citation(
                    source_id=agency.id,
                    url=agency.website or "",
                    title=agency.name,
                    quote=None,
                )
                for agency in context.agencies[:3]
            ],
            confidence="medium",
            suggested_actions=[],
            caveats=["Please verify current information at official DC government websites."],
        )
    except Exception as e:
        logger.exception(f"Error in simple chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))

