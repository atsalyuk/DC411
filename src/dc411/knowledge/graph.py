"""Knowledge graph operations."""

import logging
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dc411.db.models import KGEdge, KGNode
from dc411.models.knowledge_graph import EdgeType, NodeType

logger = logging.getLogger(__name__)


class KnowledgeGraph:
    """
    Knowledge graph operations for DC government services.
    
    Uses PostgreSQL tables for now, can be migrated to Apache AGE
    for full Cypher query support.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def add_node(
        self,
        node_id: str,
        node_type: NodeType,
        name: str,
        description: str | None = None,
        properties: dict | None = None,
    ) -> bool:
        """Add a node to the knowledge graph."""
        try:
            node = KGNode(
                id=node_id,
                node_type=node_type.value,
                name=name,
                description=description,
                properties=properties or {},
            )
            self.db.add(node)
            await self.db.commit()
            return True
        except Exception as e:
            logger.error(f"Failed to add node: {e}")
            await self.db.rollback()
            return False

    async def add_edge(
        self,
        edge_id: str,
        edge_type: EdgeType,
        source_node_id: str,
        target_node_id: str,
        properties: dict | None = None,
    ) -> bool:
        """Add an edge between two nodes."""
        try:
            edge = KGEdge(
                id=edge_id,
                edge_type=edge_type.value,
                source_node_id=source_node_id,
                target_node_id=target_node_id,
                properties=properties or {},
            )
            self.db.add(edge)
            await self.db.commit()
            return True
        except Exception as e:
            logger.error(f"Failed to add edge: {e}")
            await self.db.rollback()
            return False

    async def get_node(self, node_id: str) -> KGNode | None:
        """Get a node by ID."""
        result = await self.db.execute(
            select(KGNode).where(KGNode.id == node_id)
        )
        return result.scalar_one_or_none()

    async def get_nodes_by_type(
        self,
        node_type: NodeType,
        limit: int = 100,
    ) -> list[KGNode]:
        """Get all nodes of a specific type."""
        result = await self.db.execute(
            select(KGNode)
            .where(KGNode.node_type == node_type.value)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_related_nodes(
        self,
        node_id: str,
        edge_type: EdgeType | None = None,
        direction: str = "outgoing",
    ) -> list[tuple[KGNode, KGEdge]]:
        """
        Get nodes related to a given node.

        Args:
            node_id: Source node ID
            edge_type: Filter by edge type (optional)
            direction: 'outgoing', 'incoming', or 'both'

        Returns:
            List of (node, edge) tuples
        """
        results = []

        if direction in ("outgoing", "both"):
            query = select(KGNode, KGEdge).join(
                KGEdge, KGNode.id == KGEdge.target_node_id
            ).where(KGEdge.source_node_id == node_id)
            
            if edge_type:
                query = query.where(KGEdge.edge_type == edge_type.value)
            
            result = await self.db.execute(query)
            results.extend(result.all())

        if direction in ("incoming", "both"):
            query = select(KGNode, KGEdge).join(
                KGEdge, KGNode.id == KGEdge.source_node_id
            ).where(KGEdge.target_node_id == node_id)
            
            if edge_type:
                query = query.where(KGEdge.edge_type == edge_type.value)
            
            result = await self.db.execute(query)
            results.extend(result.all())

        return results

    async def find_services_by_agency(self, agency_id: str) -> list[KGNode]:
        """Find all services provided by an agency."""
        result = await self.db.execute(
            select(KGNode)
            .join(KGEdge, KGNode.id == KGEdge.target_node_id)
            .where(
                KGEdge.source_node_id == agency_id,
                KGEdge.edge_type == EdgeType.PROVIDES.value,
            )
        )
        return list(result.scalars().all())

    async def find_documents_for_service(self, service_id: str) -> list[KGNode]:
        """Find all documents required for a service."""
        result = await self.db.execute(
            select(KGNode)
            .join(KGEdge, KGNode.id == KGEdge.target_node_id)
            .where(
                KGEdge.source_node_id == service_id,
                KGEdge.edge_type == EdgeType.REQUIRES_DOCUMENT.value,
            )
        )
        return list(result.scalars().all())

    async def search_nodes(
        self,
        query: str,
        node_type: NodeType | None = None,
        limit: int = 10,
    ) -> list[KGNode]:
        """Search nodes by name or description."""
        pattern = f"%{query}%"
        
        stmt = select(KGNode).where(
            (KGNode.name.ilike(pattern)) | (KGNode.description.ilike(pattern))
        )
        
        if node_type:
            stmt = stmt.where(KGNode.node_type == node_type.value)
        
        stmt = stmt.limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

