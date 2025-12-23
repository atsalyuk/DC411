"""Tests for intent router."""

import pytest

from dc411.services.router import IntentCategory, IntentRouter


class TestIntentRouter:
    """Tests for IntentRouter."""

    def test_quick_classify_find_agency(self):
        """Test quick classification for find agency intent."""
        router = IntentRouter()

        # Test various phrasings
        test_cases = [
            "Who handles business licenses?",
            "Which agency deals with parking permits?",
            "Where do I go for a driver's license?",
            "Who do I contact about property taxes?",
        ]

        for query in test_cases:
            result = router._quick_classify(query)
            assert result is not None, f"Failed for: {query}"
            assert result.intent == IntentCategory.FIND_AGENCY
            assert result.confidence >= 0.8

    def test_quick_classify_how_to(self):
        """Test quick classification for how-to intent."""
        router = IntentRouter()

        test_cases = [
            "How do I get a business license?",
            "How to register a vehicle in DC?",
            "What are the steps to open a restaurant?",
            "Process for getting a building permit",
        ]

        for query in test_cases:
            result = router._quick_classify(query)
            assert result is not None, f"Failed for: {query}"
            assert result.intent == IntentCategory.HOW_TO
            assert result.confidence >= 0.8

    def test_quick_classify_requirements(self):
        """Test quick classification for requirements intent."""
        router = IntentRouter()

        test_cases = [
            "What do I need for a driver's license?",
            "Requirements for a business license",
            "Documents needed for vehicle registration",
            "What's required to get a permit?",
        ]

        for query in test_cases:
            result = router._quick_classify(query)
            assert result is not None, f"Failed for: {query}"
            assert result.intent == IntentCategory.REQUIREMENTS
            assert result.confidence >= 0.8

    def test_extract_topics(self):
        """Test topic extraction from queries."""
        router = IntentRouter()

        query = "How do I get a business license for my restaurant?"
        topics = router._extract_topics(query)

        assert "license" in topics
        assert "business" in topics
        assert "restaurant" in topics

    def test_fallback_classification(self):
        """Test fallback classification."""
        router = IntentRouter()
        result = router._fallback_classification("some random query about taxes")

        assert result.intent == IntentCategory.GENERAL_INFO
        assert result.confidence == 0.5
        assert "tax" in result.entities.get("topic", [])

