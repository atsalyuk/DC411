#!/usr/bin/env python3
"""Build the knowledge graph with agencies, services, and relationships."""

import asyncio
import json
import sys
from pathlib import Path
from uuid import uuid4

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from dc411.config import get_settings
from dc411.models.knowledge_graph import NodeType, EdgeType

settings = get_settings()


async def build_knowledge_graph():
    """Build the knowledge graph from seed data."""
    engine = create_async_engine(settings.database_url, echo=True)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    # Load seed data
    data_dir = Path(__file__).parent.parent / "data" / "seed"
    
    with open(data_dir / "agencies.json") as f:
        agencies = json.load(f)
    
    with open(data_dir / "services.json") as f:
        services = json.load(f)
    
    with open(data_dir / "topics.json") as f:
        topics = json.load(f)

    async with async_session() as session:
        # Create agency nodes
        print("Creating agency nodes...")
        for agency in agencies:
            await session.execute(
                text("""
                    INSERT INTO kg_nodes (id, node_type, name, description, properties)
                    VALUES (:id, :node_type, :name, :description, :properties::jsonb)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        description = EXCLUDED.description,
                        properties = EXCLUDED.properties
                """),
                {
                    "id": f"agency:{agency['id']}",
                    "node_type": NodeType.AGENCY.value,
                    "name": agency["name"],
                    "description": agency.get("description"),
                    "properties": json.dumps({
                        "acronym": agency.get("acronym"),
                        "website": agency.get("website"),
                        "phone": agency.get("phone"),
                        "jurisdiction_areas": agency.get("jurisdiction_areas", []),
                    }),
                },
            )
            print(f"  Created node: agency:{agency['id']}")

        # Create service nodes and PROVIDES edges
        print("\nCreating service nodes...")
        for service in services:
            # Create service node
            await session.execute(
                text("""
                    INSERT INTO kg_nodes (id, node_type, name, description, properties)
                    VALUES (:id, :node_type, :name, :description, :properties::jsonb)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        description = EXCLUDED.description,
                        properties = EXCLUDED.properties
                """),
                {
                    "id": service["id"],
                    "node_type": NodeType.SERVICE.value,
                    "name": service["name"],
                    "description": service.get("description"),
                    "properties": json.dumps({
                        "eligibility_criteria": service.get("eligibility_criteria", []),
                        "required_documents": service.get("required_documents", []),
                        "fees": service.get("fees", {}),
                        "typical_timeline": service.get("typical_timeline"),
                        "submission_channels": service.get("submission_channels", []),
                        "online_url": service.get("online_url"),
                    }),
                },
            )
            print(f"  Created node: {service['id']}")

            # Create PROVIDES edge from agency to service
            agency_id = service.get("owning_agency_id")
            if agency_id:
                edge_id = f"edge:{agency_id}:provides:{service['id']}"
                await session.execute(
                    text("""
                        INSERT INTO kg_edges (id, edge_type, source_node_id, target_node_id, properties)
                        VALUES (:id, :edge_type, :source, :target, :properties::jsonb)
                        ON CONFLICT (id) DO UPDATE SET
                            edge_type = EXCLUDED.edge_type
                    """),
                    {
                        "id": edge_id,
                        "edge_type": EdgeType.PROVIDES.value,
                        "source": f"agency:{agency_id}",
                        "target": service["id"],
                        "properties": json.dumps({}),
                    },
                )
                print(f"  Created edge: agency:{agency_id} --PROVIDES--> {service['id']}")

            # Create document nodes for required documents
            for doc_name in service.get("required_documents", []):
                doc_id = f"doc:{service['id']}:{doc_name.lower().replace(' ', '_')[:30]}"
                
                # Create document node
                await session.execute(
                    text("""
                        INSERT INTO kg_nodes (id, node_type, name, description, properties)
                        VALUES (:id, :node_type, :name, :description, :properties::jsonb)
                        ON CONFLICT (id) DO NOTHING
                    """),
                    {
                        "id": doc_id,
                        "node_type": NodeType.DOCUMENT.value,
                        "name": doc_name,
                        "description": f"Required document for {service['name']}",
                        "properties": json.dumps({
                            "document_type": "form",
                            "related_service_ids": [service["id"]],
                        }),
                    },
                )

                # Create REQUIRES_DOCUMENT edge
                edge_id = f"edge:{service['id']}:requires:{doc_id}"
                await session.execute(
                    text("""
                        INSERT INTO kg_edges (id, edge_type, source_node_id, target_node_id, properties)
                        VALUES (:id, :edge_type, :source, :target, :properties::jsonb)
                        ON CONFLICT (id) DO NOTHING
                    """),
                    {
                        "id": edge_id,
                        "edge_type": EdgeType.REQUIRES_DOCUMENT.value,
                        "source": service["id"],
                        "target": doc_id,
                        "properties": json.dumps({}),
                    },
                )

        # Create topic nodes and relationships
        print("\nCreating topic nodes...")
        for topic in topics:
            # Create topic node
            await session.execute(
                text("""
                    INSERT INTO kg_nodes (id, node_type, name, description, properties)
                    VALUES (:id, :node_type, :name, :description, :properties::jsonb)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        description = EXCLUDED.description,
                        properties = EXCLUDED.properties
                """),
                {
                    "id": f"topic:{topic['id']}",
                    "node_type": NodeType.TOPIC.value,
                    "name": topic["name"],
                    "description": topic.get("description"),
                    "properties": json.dumps({
                        "common_questions": topic.get("common_questions", []),
                    }),
                },
            )
            print(f"  Created node: topic:{topic['id']}")

            # Create RELATED_TO edges from agencies to topics
            for agency_id in topic.get("related_agencies", []):
                edge_id = f"edge:agency:{agency_id}:related:{topic['id']}"
                await session.execute(
                    text("""
                        INSERT INTO kg_edges (id, edge_type, source_node_id, target_node_id, properties)
                        VALUES (:id, :edge_type, :source, :target, :properties::jsonb)
                        ON CONFLICT (id) DO NOTHING
                    """),
                    {
                        "id": edge_id,
                        "edge_type": EdgeType.RELATED_TO.value,
                        "source": f"agency:{agency_id}",
                        "target": f"topic:{topic['id']}",
                        "properties": json.dumps({}),
                    },
                )

        await session.commit()

        # Print summary
        result = await session.execute(text("SELECT COUNT(*) FROM kg_nodes"))
        node_count = result.scalar()
        result = await session.execute(text("SELECT COUNT(*) FROM kg_edges"))
        edge_count = result.scalar()

        print(f"\n✅ Knowledge graph built successfully!")
        print(f"   Nodes: {node_count}")
        print(f"   Edges: {edge_count}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(build_knowledge_graph())

