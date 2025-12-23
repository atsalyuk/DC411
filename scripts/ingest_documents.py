#!/usr/bin/env python3
"""
Ingest documents and create embeddings for RAG.

This script:
1. Creates source documents from agency descriptions
2. Chunks the content
3. Generates embeddings using OpenAI
4. Stores in pgvector for semantic search
"""

import asyncio
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from dc411.config import get_settings
from dc411.llm.embeddings import EmbeddingService

settings = get_settings()


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into overlapping chunks."""
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start = end - overlap
    
    return chunks


async def ingest_agency_documents():
    """Create searchable documents from agency data."""
    engine = create_async_engine(settings.database_url, echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    embedding_service = EmbeddingService()

    # Load agency data
    data_dir = Path(__file__).parent.parent / "data" / "seed"
    
    with open(data_dir / "agencies.json") as f:
        agencies = json.load(f)
    
    with open(data_dir / "services.json") as f:
        services = json.load(f)

    async with async_session() as session:
        print("Creating agency documents...")
        
        for agency in agencies:
            # Create a comprehensive document for each agency
            doc_content = f"""
{agency['name']} ({agency.get('acronym', '')})

{agency.get('description', '')}

Services and Jurisdiction:
{', '.join(agency.get('jurisdiction_areas', []))}

Contact Information:
- Website: {agency.get('website', 'N/A')}
- Phone: {agency.get('phone', 'N/A')}
- Email: {agency.get('email', 'N/A')}
- Address: {agency.get('address', 'N/A')}
- Hours: {agency.get('hours', 'N/A')}
            """.strip()

            doc_id = f"doc:agency:{agency['id']}"
            content_hash = hashlib.sha256(doc_content.encode()).hexdigest()[:16]

            # Insert source document
            await session.execute(
                text("""
                    INSERT INTO source_documents (id, source_type, url, title, content_text, content_hash, is_authoritative, crawled_at)
                    VALUES (:id, :source_type, :url, :title, :content, :hash, :auth, :crawled)
                    ON CONFLICT (id) DO UPDATE SET
                        content_text = EXCLUDED.content_text,
                        content_hash = EXCLUDED.content_hash,
                        crawled_at = EXCLUDED.crawled_at
                """),
                {
                    "id": doc_id,
                    "source_type": "manual_entry",
                    "url": agency.get("website"),
                    "title": agency["name"],
                    "content": doc_content,
                    "hash": content_hash,
                    "auth": True,
                    "crawled": datetime.now(timezone.utc),
                },
            )
            print(f"  Created document: {agency['name']}")

            # Chunk and embed
            chunks = chunk_text(doc_content)
            texts_to_embed = []
            chunk_ids = []
            
            for i, chunk in enumerate(chunks):
                chunk_id = f"{doc_id}:chunk:{i}"
                chunk_ids.append(chunk_id)
                texts_to_embed.append(chunk)

            # Generate embeddings in batch
            print(f"    Generating {len(texts_to_embed)} embeddings...")
            embeddings = await embedding_service.embed_texts(texts_to_embed)

            # Insert chunks with embeddings
            for i, (chunk_id, chunk_text, embedding) in enumerate(zip(chunk_ids, chunks, embeddings)):
                await session.execute(
                    text("""
                        INSERT INTO document_chunks (id, source_document_id, chunk_index, text, embedding, metadata)
                        VALUES (:id, :source_id, :idx, :text, :embedding::vector, :metadata::jsonb)
                        ON CONFLICT (id) DO UPDATE SET
                            text = EXCLUDED.text,
                            embedding = EXCLUDED.embedding
                    """),
                    {
                        "id": chunk_id,
                        "source_id": doc_id,
                        "idx": i,
                        "text": chunk_text,
                        "embedding": str(embedding),
                        "metadata": json.dumps({"agency_id": agency["id"]}),
                    },
                )

        print("\nCreating service documents...")
        
        for service in services:
            # Create a comprehensive document for each service
            doc_content = f"""
{service['name']}

{service.get('description', '')}

Eligibility Requirements:
{chr(10).join('- ' + req for req in service.get('eligibility_criteria', []))}

Required Documents:
{chr(10).join('- ' + doc for doc in service.get('required_documents', []))}

Fees:
{chr(10).join(f'- {k}: ${v}' if isinstance(v, (int, float)) else f'- {k}: {v}' for k, v in service.get('fees', {}).items())}

Timeline: {service.get('typical_timeline', 'Varies')}

How to Apply: {', '.join(service.get('submission_channels', []))}
Online: {service.get('online_url', 'N/A')}
            """.strip()

            doc_id = f"doc:service:{service['id']}"
            content_hash = hashlib.sha256(doc_content.encode()).hexdigest()[:16]

            # Insert source document
            await session.execute(
                text("""
                    INSERT INTO source_documents (id, source_type, url, title, content_text, content_hash, is_authoritative, crawled_at)
                    VALUES (:id, :source_type, :url, :title, :content, :hash, :auth, :crawled)
                    ON CONFLICT (id) DO UPDATE SET
                        content_text = EXCLUDED.content_text,
                        content_hash = EXCLUDED.content_hash,
                        crawled_at = EXCLUDED.crawled_at
                """),
                {
                    "id": doc_id,
                    "source_type": "manual_entry",
                    "url": service.get("online_url"),
                    "title": service["name"],
                    "content": doc_content,
                    "hash": content_hash,
                    "auth": True,
                    "crawled": datetime.now(timezone.utc),
                },
            )
            print(f"  Created document: {service['name']}")

            # Chunk and embed
            chunks = chunk_text(doc_content)
            texts_to_embed = []
            chunk_ids = []
            
            for i, chunk in enumerate(chunks):
                chunk_id = f"{doc_id}:chunk:{i}"
                chunk_ids.append(chunk_id)
                texts_to_embed.append(chunk)

            # Generate embeddings in batch
            print(f"    Generating {len(texts_to_embed)} embeddings...")
            embeddings = await embedding_service.embed_texts(texts_to_embed)

            # Insert chunks with embeddings
            for i, (chunk_id, chunk_text, embedding) in enumerate(zip(chunk_ids, chunks, embeddings)):
                await session.execute(
                    text("""
                        INSERT INTO document_chunks (id, source_document_id, chunk_index, text, embedding, metadata)
                        VALUES (:id, :source_id, :idx, :text, :embedding::vector, :metadata::jsonb)
                        ON CONFLICT (id) DO UPDATE SET
                            text = EXCLUDED.text,
                            embedding = EXCLUDED.embedding
                    """),
                    {
                        "id": chunk_id,
                        "source_id": doc_id,
                        "idx": i,
                        "text": chunk_text,
                        "embedding": str(embedding),
                        "metadata": json.dumps({"service_id": service["id"]}),
                    },
                )

        await session.commit()

        # Print summary
        result = await session.execute(text("SELECT COUNT(*) FROM source_documents"))
        doc_count = result.scalar()
        result = await session.execute(text("SELECT COUNT(*) FROM document_chunks"))
        chunk_count = result.scalar()

        print(f"\n✅ Document ingestion complete!")
        print(f"   Documents: {doc_count}")
        print(f"   Chunks with embeddings: {chunk_count}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(ingest_agency_documents())

