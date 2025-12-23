"""Intent classification and routing."""

import json
import logging
from enum import Enum
from typing import Any

from pydantic import BaseModel

from dc411.llm.cerebras import CerebrasClient
from dc411.llm.prompts import INTENT_CLASSIFICATION_PROMPT

logger = logging.getLogger(__name__)


class IntentCategory(str, Enum):
    """Categories of user intent."""

    FIND_AGENCY = "find_agency"
    HOW_TO = "how_to"
    REQUIREMENTS = "requirements"
    REGULATION_LOOKUP = "regulation"
    STATUS_CHECK = "status"
    COMPLAINT = "complaint"
    DOCUMENT_REQUEST = "document"
    GENERAL_INFO = "general"
    OUT_OF_SCOPE = "out_of_scope"


class RoutingDecision(BaseModel):
    """Result of intent classification."""

    intent: IntentCategory
    confidence: float
    entities: dict[str, list[str]]
    retrieval_strategy: list[str]
    needs_clarification: bool = False
    clarification_prompt: str | None = None


class IntentRouter:
    """Classifies user intent and determines retrieval strategy."""

    # Mapping from intent to retrieval strategies
    STRATEGY_MAP = {
        IntentCategory.FIND_AGENCY: ["agency_lookup", "vector"],
        IntentCategory.HOW_TO: ["graph", "vector", "agency_lookup"],
        IntentCategory.REQUIREMENTS: ["graph", "vector"],
        IntentCategory.REGULATION_LOOKUP: ["vector", "graph"],
        IntentCategory.STATUS_CHECK: ["agency_lookup"],
        IntentCategory.COMPLAINT: ["agency_lookup", "vector"],
        IntentCategory.DOCUMENT_REQUEST: ["graph", "vector"],
        IntentCategory.GENERAL_INFO: ["vector", "agency_lookup"],
        IntentCategory.OUT_OF_SCOPE: [],
    }

    def __init__(self):
        self.llm = CerebrasClient()

    async def classify(self, query: str) -> RoutingDecision:
        """
        Classify user intent and determine retrieval strategy.

        Args:
            query: User's natural language question

        Returns:
            RoutingDecision with intent, entities, and strategy
        """
        # First try keyword-based classification for common patterns
        quick_result = self._quick_classify(query)
        if quick_result and quick_result.confidence > 0.8:
            return quick_result

        # Use LLM for more complex classification
        try:
            prompt = INTENT_CLASSIFICATION_PROMPT.format(question=query)
            response = await self.llm.complete(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=500,
            )

            # Parse JSON response
            result = self._parse_classification(response)
            return result

        except Exception as e:
            logger.warning(f"LLM classification failed: {e}, using fallback")
            return self._fallback_classification(query)

    def _quick_classify(self, query: str) -> RoutingDecision | None:
        """Quick keyword-based classification for common patterns."""
        query_lower = query.lower()

        # Find agency patterns
        if any(
            phrase in query_lower
            for phrase in ["who handles", "which agency", "where do i go", "who do i contact"]
        ):
            return RoutingDecision(
                intent=IntentCategory.FIND_AGENCY,
                confidence=0.9,
                entities={"topic": self._extract_topics(query)},
                retrieval_strategy=self.STRATEGY_MAP[IntentCategory.FIND_AGENCY],
            )

        # How-to patterns
        if any(
            phrase in query_lower
            for phrase in ["how do i", "how to", "what are the steps", "process for"]
        ):
            return RoutingDecision(
                intent=IntentCategory.HOW_TO,
                confidence=0.85,
                entities={"topic": self._extract_topics(query)},
                retrieval_strategy=self.STRATEGY_MAP[IntentCategory.HOW_TO],
            )

        # Requirements patterns
        if any(
            phrase in query_lower
            for phrase in ["what do i need", "requirements for", "documents needed", "what's required"]
        ):
            return RoutingDecision(
                intent=IntentCategory.REQUIREMENTS,
                confidence=0.85,
                entities={"topic": self._extract_topics(query)},
                retrieval_strategy=self.STRATEGY_MAP[IntentCategory.REQUIREMENTS],
            )

        return None

    def _extract_topics(self, query: str) -> list[str]:
        """Extract topic keywords from query."""
        # Simple keyword extraction - will be enhanced with NER
        common_topics = [
            "license",
            "permit",
            "tax",
            "registration",
            "business",
            "vehicle",
            "driver",
            "property",
            "housing",
            "restaurant",
            "parking",
            "ticket",
            "complaint",
            "inspection",
        ]
        query_lower = query.lower()
        return [topic for topic in common_topics if topic in query_lower]

    def _parse_classification(self, response: str) -> RoutingDecision:
        """Parse LLM classification response."""
        try:
            # Extract JSON from response
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                json_str = response[start:end]
                data = json.loads(json_str)

                intent_str = data.get("intent", "general").upper()
                try:
                    intent = IntentCategory(intent_str.lower())
                except ValueError:
                    intent = IntentCategory.GENERAL_INFO

                return RoutingDecision(
                    intent=intent,
                    confidence=float(data.get("confidence", 0.7)),
                    entities=data.get("entities", {}),
                    retrieval_strategy=self.STRATEGY_MAP.get(
                        intent, self.STRATEGY_MAP[IntentCategory.GENERAL_INFO]
                    ),
                )
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.warning(f"Failed to parse classification: {e}")

        return self._fallback_classification("")

    def _fallback_classification(self, query: str) -> RoutingDecision:
        """Fallback classification when LLM fails."""
        return RoutingDecision(
            intent=IntentCategory.GENERAL_INFO,
            confidence=0.5,
            entities={"topic": self._extract_topics(query)},
            retrieval_strategy=self.STRATEGY_MAP[IntentCategory.GENERAL_INFO],
        )

