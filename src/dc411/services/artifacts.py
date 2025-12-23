"""Artifact generation service for emails, checklists, and documents."""

import logging
from enum import Enum

from dc411.llm.cerebras import CerebrasClient
from dc411.llm.prompts import ARTIFACT_GENERATION_PROMPT

logger = logging.getLogger(__name__)


class ArtifactType(str, Enum):
    """Types of artifacts that can be generated."""

    EMAIL_DRAFT = "email_draft"
    CHECKLIST = "checklist"
    DOCUMENT_PACKET = "document_packet"
    SUMMARY = "summary"


class ArtifactGenerator:
    """Generates artifacts like email drafts, checklists, etc."""

    def __init__(self):
        self.llm = CerebrasClient()

    async def generate(
        self,
        artifact_type: ArtifactType,
        request: str,
        context: str,
    ) -> dict:
        """
        Generate an artifact based on user request.

        Args:
            artifact_type: Type of artifact to generate
            request: User's request/description
            context: Relevant context from retrieval

        Returns:
            Dict with artifact content and metadata
        """
        prompt = ARTIFACT_GENERATION_PROMPT.format(
            request=request,
            artifact_type=artifact_type.value,
            context=context,
        )

        content = await self.llm.complete(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4,
            max_tokens=2000,
        )

        return {
            "type": artifact_type.value,
            "content": content,
            "requires_approval": True,
            "editable": True,
        }

    async def generate_email(
        self,
        recipient_agency: str,
        subject: str,
        user_situation: str,
        context: str,
    ) -> dict:
        """Generate an email draft to a DC agency."""
        request = f"""
        Generate a professional email to {recipient_agency} about: {subject}
        
        User's situation: {user_situation}
        """

        return await self.generate(
            artifact_type=ArtifactType.EMAIL_DRAFT,
            request=request,
            context=context,
        )

    async def generate_checklist(
        self,
        service_name: str,
        context: str,
    ) -> dict:
        """Generate a checklist for completing a service."""
        request = f"Generate a step-by-step checklist for: {service_name}"

        return await self.generate(
            artifact_type=ArtifactType.CHECKLIST,
            request=request,
            context=context,
        )

    async def generate_document_packet(
        self,
        service_name: str,
        context: str,
    ) -> dict:
        """Generate a list of required documents for a service."""
        request = f"List all required documents for: {service_name}"

        return await self.generate(
            artifact_type=ArtifactType.DOCUMENT_PACKET,
            request=request,
            context=context,
        )

