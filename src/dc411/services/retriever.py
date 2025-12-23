"""Hybrid retrieval service combining vector search and graph queries."""

import logging
from dataclasses import dataclass, field

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dc411.db.models import Agency, DocumentChunk, SourceDocument
from dc411.llm.embeddings import EmbeddingService
from dc411.models.agency import AgencyResponse

logger = logging.getLogger(__name__)


@dataclass
class RetrievalResult:
    """Result of hybrid retrieval."""

    agencies: list[AgencyResponse] = field(default_factory=list)
    chunks: list[dict] = field(default_factory=list)
    graph_nodes: list[dict] = field(default_factory=list)


class Retriever:
    """Hybrid retrieval combining vector search, agency lookup, and graph queries."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.embedding_service = EmbeddingService()

    async def retrieve(
        self,
        query: str,
        strategies: list[str] | None = None,
        max_results: int = 10,
    ) -> RetrievalResult:
        """
        Retrieve relevant context using multiple strategies.

        Args:
            query: User's question
            strategies: List of retrieval strategies to use
            max_results: Maximum results per strategy

        Returns:
            RetrievalResult with agencies, chunks, and graph nodes
        """
        if strategies is None:
            strategies = ["agency_lookup", "vector"]

        result = RetrievalResult()

        # Run retrieval strategies
        if "agency_lookup" in strategies:
            result.agencies = await self._search_agencies(query, max_results)

        if "vector" in strategies:
            result.chunks = await self._vector_search(query, max_results)

        if "graph" in strategies:
            result.graph_nodes = await self._graph_search(query, max_results)

        return result

    async def _search_agencies(self, query: str, limit: int) -> list[AgencyResponse]:
        """Search agencies by name, acronym, or description."""
        search_pattern = f"%{query}%"

        # Full-text search on agencies
        stmt = (
            select(Agency)
            .where(
                (Agency.name.ilike(search_pattern))
                | (Agency.acronym.ilike(search_pattern))
                | (Agency.description.ilike(search_pattern))
            )
            .limit(limit)
        )

        result = await self.db.execute(stmt)
        agencies = result.scalars().all()

        # If no direct matches, try keyword extraction
        if not agencies:
            keywords = self._extract_keywords(query)
            for keyword in keywords:
                pattern = f"%{keyword}%"
                stmt = (
                    select(Agency)
                    .where(
                        (Agency.name.ilike(pattern))
                        | (Agency.description.ilike(pattern))
                    )
                    .limit(limit)
                )
                result = await self.db.execute(stmt)
                agencies = result.scalars().all()
                if agencies:
                    break

        return [AgencyResponse.model_validate(a) for a in agencies]

    async def _vector_search(self, query: str, limit: int) -> list[dict]:
        """Semantic search using embeddings."""
        try:
            # Generate query embedding
            query_embedding = await self.embedding_service.embed_text(query)

            # Vector similarity search using pgvector
            # Using cosine distance (<=>)
            stmt = text("""
                SELECT 
                    dc.id,
                    dc.text,
                    dc.metadata,
                    sd.title as source_title,
                    sd.url as source_url,
                    dc.embedding <=> :embedding AS distance
                FROM document_chunks dc
                JOIN source_documents sd ON dc.source_document_id = sd.id
                WHERE dc.embedding IS NOT NULL
                ORDER BY dc.embedding <=> :embedding
                LIMIT :limit
            """)

            result = await self.db.execute(
                stmt,
                {"embedding": str(query_embedding), "limit": limit},
            )
            rows = result.fetchall()

            return [
                {
                    "id": row.id,
                    "text": row.text,
                    "metadata": row.metadata,
                    "source_title": row.source_title,
                    "source_url": row.source_url,
                    "distance": row.distance,
                }
                for row in rows
            ]

        except Exception as e:
            logger.warning(f"Vector search failed: {e}")
            return []

    async def _graph_search(self, query: str, limit: int) -> list[dict]:
        """Query knowledge graph for related nodes."""
        # Placeholder for graph queries - will be implemented with AGE
        # For now, return empty list
        return []

    def _extract_keywords(self, query: str) -> list[str]:
        """Extract search keywords from query."""
        # Common stopwords to filter out
        stopwords = {
            "a", "an", "the", "is", "are", "was", "were", "be", "been",
            "being", "have", "has", "had", "do", "does", "did", "will",
            "would", "could", "should", "may", "might", "must", "shall",
            "can", "need", "dare", "ought", "used", "to", "of", "in",
            "for", "on", "with", "at", "by", "from", "as", "into",
            "through", "during", "before", "after", "above", "below",
            "between", "under", "again", "further", "then", "once",
            "here", "there", "when", "where", "why", "how", "all",
            "each", "few", "more", "most", "other", "some", "such",
            "no", "nor", "not", "only", "own", "same", "so", "than",
            "too", "very", "just", "i", "me", "my", "we", "our", "you",
            "your", "he", "him", "his", "she", "her", "it", "its",
            "they", "them", "their", "what", "which", "who", "whom",
            "this", "that", "these", "those", "am", "dc", "washington",
        }

        words = query.lower().split()
        keywords = [w for w in words if w not in stopwords and len(w) > 2]
        return keywords[:5]  # Limit to top 5 keywords

    def format_context(self, result: RetrievalResult) -> str:
        """Format retrieval result as context string for LLM."""
        parts = []

        if result.agencies:
            parts.append("RELEVANT DC AGENCIES:")
            for agency in result.agencies:
                agency_info = f"\n- {agency.name}"
                if agency.acronym:
                    agency_info += f" ({agency.acronym})"
                if agency.description:
                    agency_info += f": {agency.description}"
                if agency.website:
                    agency_info += f"\n  Website: {agency.website}"
                if agency.phone:
                    agency_info += f"\n  Phone: {agency.phone}"
                if agency.address:
                    agency_info += f"\n  Address: {agency.address}"
                parts.append(agency_info)

        if result.chunks:
            parts.append("\nRELEVANT DOCUMENTS:")
            for chunk in result.chunks:
                parts.append(f"\n[Source: {chunk.get('source_title', 'Unknown')}]")
                parts.append(chunk.get("text", "")[:500])
                if chunk.get("source_url"):
                    parts.append(f"URL: {chunk['source_url']}")

        if result.graph_nodes:
            parts.append("\nRELATED SERVICES/PROCESSES:")
            for node in result.graph_nodes:
                parts.append(f"- {node.get('name', 'Unknown')}: {node.get('description', '')}")

        return "\n".join(parts) if parts else "No specific context found."

