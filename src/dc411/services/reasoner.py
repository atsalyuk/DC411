"""Reasoning engine that orchestrates retrieval and LLM response generation."""

import logging
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from dc411.llm.cerebras import CerebrasClient
from dc411.llm.prompts import RESPONSE_GENERATION_PROMPT, SYSTEM_PROMPT
from dc411.models.conversation import ChatResponse, Citation, SuggestedAction
from dc411.services.retriever import Retriever
from dc411.services.router import IntentCategory, IntentRouter

logger = logging.getLogger(__name__)

# Topics that require extra caution
HIGH_RISK_TOPICS = [
    "immigration",
    "criminal",
    "eviction",
    "custody",
    "tax liability",
    "lawsuit",
    "arrest",
    "deportation",
]


class Reasoner:
    """
    Orchestrates the full reasoning pipeline:
    1. Classify intent
    2. Retrieve relevant context
    3. Generate grounded response
    4. Add citations and suggested actions
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.router = IntentRouter()
        self.retriever = Retriever(db)
        self.llm = CerebrasClient()

    async def process_query(
        self,
        query: str,
        conversation_id: str | None = None,
    ) -> ChatResponse:
        """
        Process a user query and generate a grounded response.

        Args:
            query: User's natural language question
            conversation_id: Optional conversation ID for context

        Returns:
            ChatResponse with answer, citations, and suggested actions
        """
        # Generate IDs
        conv_id = conversation_id or str(uuid4())
        msg_id = str(uuid4())

        # Step 1: Classify intent
        routing = await self.router.classify(query)
        logger.info(f"Intent: {routing.intent}, confidence: {routing.confidence}")

        # Handle out-of-scope queries
        if routing.intent == IntentCategory.OUT_OF_SCOPE:
            return ChatResponse(
                conversation_id=conv_id,
                message_id=msg_id,
                answer="I'm sorry, but I can only help with questions about Washington, DC government services, agencies, and regulations. Could you please rephrase your question to be about a DC government topic?",
                confidence="high",
                caveats=[],
            )

        # Step 2: Retrieve relevant context
        context = await self.retriever.retrieve(
            query=query,
            strategies=routing.retrieval_strategy,
        )

        # Step 3: Generate response
        context_text = self.retriever.format_context(context)

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT.format(retrieved_context=context_text),
            },
            {"role": "user", "content": query},
        ]

        answer = await self.llm.complete(messages, temperature=0.3)

        # Step 4: Build citations
        citations = []
        for agency in context.agencies[:3]:
            if agency.website:
                citations.append(
                    Citation(
                        source_id=agency.id,
                        url=agency.website,
                        title=agency.name,
                    )
                )

        for chunk in context.chunks[:3]:
            if chunk.get("source_url"):
                citations.append(
                    Citation(
                        source_id=chunk["id"],
                        url=chunk["source_url"],
                        title=chunk.get("source_title", "DC Government"),
                    )
                )

        # Step 5: Build suggested actions
        suggested_actions = self._build_suggested_actions(routing, context)

        # Step 6: Assess risk and add caveats
        caveats = []
        needs_human_review = False

        if self._is_high_risk(query):
            caveats.append(
                "This information is for general guidance only. "
                "For legal matters, please consult a qualified professional."
            )
            needs_human_review = True

        caveats.append(
            "Please verify current information at official DC government websites."
        )

        # Determine confidence based on context quality
        confidence = self._assess_confidence(context, routing)

        return ChatResponse(
            conversation_id=conv_id,
            message_id=msg_id,
            answer=answer,
            citations=citations,
            confidence=confidence,
            suggested_actions=suggested_actions,
            caveats=caveats,
            needs_human_review=needs_human_review,
        )

    def _build_suggested_actions(self, routing, context) -> list[SuggestedAction]:
        """Build suggested actions based on intent and context."""
        actions = []

        # Add website visits for relevant agencies
        for agency in context.agencies[:2]:
            if agency.website:
                actions.append(
                    SuggestedAction(
                        action_type="visit_url",
                        description=f"Visit {agency.name} website",
                        target=agency.website,
                        requires_approval=False,
                    )
                )

            if agency.phone:
                actions.append(
                    SuggestedAction(
                        action_type="call",
                        description=f"Call {agency.name}",
                        target=agency.phone,
                        requires_approval=False,
                    )
                )

        return actions[:4]  # Limit to 4 actions

    def _is_high_risk(self, query: str) -> bool:
        """Check if query involves high-risk topics."""
        query_lower = query.lower()
        return any(topic in query_lower for topic in HIGH_RISK_TOPICS)

    def _assess_confidence(self, context, routing) -> str:
        """Assess response confidence based on context quality."""
        # High confidence: good context and high routing confidence
        if context.agencies and routing.confidence > 0.8:
            return "high"

        # Medium confidence: some context or moderate routing confidence
        if context.agencies or context.chunks or routing.confidence > 0.6:
            return "medium"

        # Low confidence: poor context
        return "low"

