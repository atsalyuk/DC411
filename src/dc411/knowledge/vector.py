"""Vector search operations using pgvector."""

import logging
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from dc411.llm.embeddings import EmbeddingService

logger = logging.getLogger(__name__)


class VectorSearch:
    """Semantic search using pgvector embeddings."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.embedding_service = EmbeddingService()

    async def search(
        self,
        query: str,
        limit: int = 10,
        threshold: float = 0.8,
    ) -> list[dict]:
        """
        Search for similar document chunks.

        Args:
            query: Search query
            limit: Maximum results
            threshold: Maximum distance threshold (lower is more similar)

        Returns:
            List of matching chunks with metadata
        """
        try:
            # Generate query embedding
            query_embedding = await self.embedding_service.embed_text(query)

            # Vector similarity search
            stmt = text("""
                SELECT 
                    dc.id,
                    dc.text,
                    dc.metadata,
                    dc.chunk_index,
                    sd.id as source_id,
                    sd.title as source_title,
                    sd.url as source_url,
                    sd.source_type,
                    1 - (dc.embedding <=> :embedding::vector) AS similarity
                FROM document_chunks dc
                JOIN source_documents sd ON dc.source_document_id = sd.id
                WHERE dc.embedding IS NOT NULL
                ORDER BY dc.embedding <=> :embedding::vector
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
                    "chunk_index": row.chunk_index,
                    "source_id": row.source_id,
                    "source_title": row.source_title,
                    "source_url": row.source_url,
                    "source_type": row.source_type,
                    "similarity": float(row.similarity),
                }
                for row in rows
            ]

        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            return []

    async def add_chunk(
        self,
        chunk_id: str,
        source_document_id: str,
        text: str,
        chunk_index: int,
        metadata: dict | None = None,
    ) -> bool:
        """
        Add a document chunk with embedding.

        Args:
            chunk_id: Unique chunk ID
            source_document_id: Parent document ID
            text: Chunk text content
            chunk_index: Position in document
            metadata: Additional metadata

        Returns:
            True if successful
        """
        try:
            # Generate embedding
            embedding = await self.embedding_service.embed_text(text)

            # Insert chunk
            stmt = text("""
                INSERT INTO document_chunks (id, source_document_id, chunk_index, text, embedding, metadata)
                VALUES (:id, :source_id, :chunk_index, :text, :embedding::vector, :metadata::jsonb)
                ON CONFLICT (id) DO UPDATE SET
                    text = EXCLUDED.text,
                    embedding = EXCLUDED.embedding,
                    metadata = EXCLUDED.metadata
            """)

            await self.db.execute(
                stmt,
                {
                    "id": chunk_id,
                    "source_id": source_document_id,
                    "chunk_index": chunk_index,
                    "text": text,
                    "embedding": str(embedding),
                    "metadata": str(metadata or {}),
                },
            )
            await self.db.commit()
            return True

        except Exception as e:
            logger.error(f"Failed to add chunk: {e}")
            await self.db.rollback()
            return False

