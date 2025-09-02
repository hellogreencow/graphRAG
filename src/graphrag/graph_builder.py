"""Graph builder for converting mindmaps to knowledge graphs."""
import asyncio
from typing import Dict, List, Optional, Any, Union, Set
from abc import ABC, abstractmethod
import logging

import networkx as nx

try:
    from neo4j import GraphDatabase, AsyncGraphDatabase
except ImportError:
    # Neo4j not available, will use NetworkX only
    GraphDatabase = None
    AsyncGraphDatabase = None

from models import MindmapNode, GraphNode, GraphRelation, NodeType, RelationType, Triple, RAGContext
from config import settings

logger = logging.getLogger(__name__)


class GraphBackend(ABC):
    """Abstract base class for graph backends."""

    @abstractmethod
    async def create_node(self, node: GraphNode) -> None:
        """Create a node in the graph."""
        pass

    @abstractmethod
    async def create_relation(self, relation: GraphRelation) -> None:
        """Create a relationship between nodes."""
        pass

    @abstractmethod
    async def get_node_neighborhood(self, node_ids: List[str], depth: int = 2) -> RAGContext:
        """Get neighborhood of nodes for RAG context."""
        pass

    @abstractmethod
    async def search_nodes(self, query: str, limit: int = 10) -> List[GraphNode]:
        """Search for nodes by text query."""
        pass

    @abstractmethod
    async def clear_graph(self) -> None:
        """Clear all data from the graph."""
        pass


class NetworkXBackend(GraphBackend):
    """NetworkX-based graph backend for local testing."""

    def __init__(self):
        self.graph = nx.DiGraph()
        self.node_index = {}  # For text search simulation

    async def create_node(self, node: GraphNode) -> None:
        """Create a node in NetworkX graph."""
        self.graph.add_node(node.id, **node.properties, label=node.label.value)
        # Simple text index for search
        text_content = f"{node.properties.get('title', '')} {node.properties.get('summary', '')}"
        self.node_index[node.id] = text_content.lower()

    async def create_relation(self, relation: GraphRelation) -> None:
        """Create a relationship in NetworkX graph."""
        self.graph.add_edge(
            relation.source_id,
            relation.target_id,
            type=relation.type.value,
            **relation.properties
        )

    async def get_node_neighborhood(self, node_ids: List[str], depth: int = 2) -> RAGContext:
        """Get neighborhood using NetworkX traversal."""
        all_nodes = set()
        all_relations = []

        for node_id in node_ids:
            if node_id not in self.graph:
                continue

            # Get subgraph within depth
            nodes_in_subgraph = nx.single_source_shortest_path_length(
                self.graph, node_id, cutoff=depth
            ).keys()
            all_nodes.update(nodes_in_subgraph)

        # Convert to GraphNode objects
        context_nodes = []
        evidence_nodes = []

        for node_id in all_nodes:
            node_data = self.graph.nodes[node_id]
            node_type = NodeType(node_data.get('label', 'Concept'))

            node = GraphNode(
                id=node_id,
                label=node_type,
                properties=dict(node_data)
            )

            if node_type == NodeType.EVIDENCE:
                evidence_nodes.append(node)
            else:
                context_nodes.append(node)

        # Get relations
        for source, target, edge_data in self.graph.edges(data=True):
            if source in all_nodes and target in all_nodes:
                relation = GraphRelation(
                    source_id=source,
                    target_id=target,
                    type=RelationType(edge_data.get('type', 'RELATES_TO')),
                    properties=edge_data
                )
                all_relations.append(relation)

        return RAGContext(
            nodes=context_nodes,
            relations=all_relations,
            evidence=evidence_nodes
        )

    async def search_nodes(self, query: str, limit: int = 10) -> List[GraphNode]:
        """Simple text search in NetworkX."""
        query_lower = query.lower()
        matches = []

        for node_id, content in self.node_index.items():
            if query_lower in content:
                node_data = self.graph.nodes[node_id]
                matches.append(GraphNode(
                    id=node_id,
                    label=NodeType(node_data.get('label', 'Concept')),
                    properties=dict(node_data)
                ))

        return matches[:limit]

    async def clear_graph(self) -> None:
        """Clear NetworkX graph."""
        self.graph.clear()
        self.node_index.clear()


class Neo4jBackend(GraphBackend):
    """Neo4j-based graph backend."""

    def __init__(self, uri: str, user: str, password: str):
        if GraphDatabase is None:
            raise ImportError("Neo4j dependencies not available. Install neo4j package.")
        self.uri = uri
        self.auth = (user, password)
        self.driver = None

    async def _ensure_driver(self):
        """Ensure Neo4j driver is initialized."""
        if self.driver is None:
            self.driver = AsyncGraphDatabase.driver(self.uri, auth=self.auth)

    async def create_node(self, node: GraphNode) -> None:
        """Create a node in Neo4j."""
        await self._ensure_driver()

        async with self.driver.session() as session:
            await session.run(
                f"MERGE (n:{node.label.value} {{id: $id}}) "
                "SET n += $properties",
                id=node.id,
                properties=node.properties
            )

    async def create_relation(self, relation: GraphRelation) -> None:
        """Create a relationship in Neo4j."""
        await self._ensure_driver()

        async with self.driver.session() as session:
            await session.run(
                "MATCH (a {id: $source_id}), (b {id: $target_id}) "
                f"MERGE (a)-[r:{relation.type.value}]->(b) "
                "SET r += $properties",
                source_id=relation.source_id,
                target_id=relation.target_id,
                properties=relation.properties
            )

    async def get_node_neighborhood(self, node_ids: List[str], depth: int = 2) -> RAGContext:
        """Get neighborhood using Neo4j Cypher queries."""
        await self._ensure_driver()

        async with self.driver.session() as session:
            # Get nodes in neighborhood
            result = await session.run(
                "UNWIND $node_ids AS node_id "
                "MATCH (start {id: node_id}) "
                "MATCH p=(start)-[*0..$depth]-(n) "
                "UNWIND nodes(p) AS node "
                "RETURN DISTINCT node",
                node_ids=node_ids,
                depth=depth
            )

            nodes = []
            async for record in result:
                node = record["node"]
                nodes.append(GraphNode(
                    id=node["id"],
                    label=NodeType(node.labels[0]) if node.labels else NodeType.CONCEPT,
                    properties=dict(node)
                ))

            # Get relations
            result = await session.run(
                "UNWIND $node_ids AS node_id "
                "MATCH (start {id: node_id}) "
                "MATCH p=(start)-[*0..$depth]-(n) "
                "UNWIND relationships(p) AS rel "
                "RETURN DISTINCT rel",
                node_ids=node_ids,
                depth=depth
            )

            relations = []
            async for record in result:
                rel = record["rel"]
                relations.append(GraphRelation(
                    source_id=rel.start_node["id"],
                    target_id=rel.end_node["id"],
                    type=RelationType(rel.type),
                    properties=dict(rel)
                ))

        # Separate evidence nodes
        evidence_nodes = [n for n in nodes if n.label == NodeType.EVIDENCE]
        context_nodes = [n for n in nodes if n.label != NodeType.EVIDENCE]

        return RAGContext(
            nodes=context_nodes,
            relations=relations,
            evidence=evidence_nodes
        )

    async def search_nodes(self, query: str, limit: int = 10) -> List[GraphNode]:
        """Search nodes using Neo4j fulltext index."""
        await self._ensure_driver()

        async with self.driver.session() as session:
            try:
                result = await session.run(
                    "CALL db.index.fulltext.queryNodes('conceptTitleIdx', $query) "
                    "YIELD node, score "
                    "RETURN node ORDER BY score DESC LIMIT $limit",
                    query=query,
                    limit=limit
                )

                nodes = []
                async for record in result:
                    node = record["node"]
                    nodes.append(GraphNode(
                        id=node["id"],
                        label=NodeType(node.labels[0]) if node.labels else NodeType.CONCEPT,
                        properties=dict(node)
                    ))

                return nodes

            except Exception as e:
                logger.warning(f"Fulltext search failed: {e}. Falling back to property search.")
                # Fallback to property search
                result = await session.run(
                    "MATCH (n) WHERE n.title CONTAINS $query OR n.summary CONTAINS $query "
                    "RETURN n LIMIT $limit",
                    query=query,
                    limit=limit
                )

                nodes = []
                async for record in result:
                    node = record["node"]
                    nodes.append(GraphNode(
                        id=node["id"],
                        label=NodeType(node.labels[0]) if node.labels else NodeType.CONCEPT,
                        properties=dict(node)
                    ))

                return nodes

    async def clear_graph(self) -> None:
        """Clear all data from Neo4j."""
        await self._ensure_driver()

        async with self.driver.session() as session:
            await session.run("MATCH (n) DETACH DELETE n")

    async def close(self):
        """Close Neo4j driver."""
        if self.driver:
            await self.driver.close()


class GraphBuilder:
    """Main graph builder class."""

    def __init__(self):
        self.backend: Optional[GraphBackend] = None
        self._used_ids = set()  # Track used node IDs to prevent duplicates

    async def initialize(self) -> None:
        """Initialize the appropriate backend."""
        if settings.use_local_graph:
            self.backend = NetworkXBackend()
        else:
            self.backend = Neo4jBackend(
                settings.neo4j_uri,
                settings.neo4j_user,
                settings.neo4j_password
            )

    async def build_from_mindmap(self, root_node: MindmapNode) -> None:
        """Build graph from mindmap structure."""
        if not self.backend:
            await self.initialize()

        triples = self._walk_mindmap(root_node)
        await self._push_triples(triples)

    def _walk_mindmap(self, node: MindmapNode, parent_id: Optional[str] = None) -> List[Triple]:
        """Walk mindmap and generate triples."""
        triples = []

        # Create unique node ID
        if node.id and node.id not in self._used_ids:
            node_id = node.id
            self._used_ids.add(node_id)
        else:
            # Generate unique ID based on title and content
            import hashlib
            content_hash = hashlib.md5(f"{node.title}:{node.text or ''}:{node.summary or ''}".encode()).hexdigest()[:8]
            node_id = f"{node.title.replace(' ', '_').replace('/', '_')[:30]}_{content_hash}"
            # Ensure uniqueness
            counter = 1
            original_id = node_id
            while node_id in self._used_ids:
                node_id = f"{original_id}_{counter}"
                counter += 1
            self._used_ids.add(node_id)
        graph_node = GraphNode(
            id=node_id,
            label=NodeType.CONCEPT,
            properties={
                "title": node.title,
                "summary": node.summary or node.notes or "",
                "tags": node.tags,
                "source_url": node.source_url
            }
        )
        triples.append(Triple(type="node", data=graph_node))

        # Create parent relationship if exists
        if parent_id:
            relation = GraphRelation(
                source_id=node_id,
                target_id=parent_id,
                type=RelationType.SUBTOPIC_OF
            )
            triples.append(Triple(type="relation", data=relation))

        # Create evidence nodes for links
        for url in node.links:
            evidence_id = f"evidence_{node_id}_{hash(url)}"
            evidence_node = GraphNode(
                id=evidence_id,
                label=NodeType.EVIDENCE,
                properties={"source_url": url}
            )
            triples.append(Triple(type="node", data=evidence_node))

            # Connect concept to evidence
            evidence_relation = GraphRelation(
                source_id=node_id,
                target_id=evidence_id,
                type=RelationType.SUPPORTED_BY
            )
            triples.append(Triple(type="relation", data=evidence_relation))

        # Process children
        for child in node.children:
            child_triples = self._walk_mindmap(child, node_id)
            triples.extend(child_triples)

        return triples

    async def _push_triples(self, triples: List[Triple]) -> None:
        """Push triples to the backend."""
        if not self.backend:
            raise ValueError("Backend not initialized")

        for triple in triples:
            if triple.type == "node":
                await self.backend.create_node(triple.data)
            elif triple.type == "relation":
                await self.backend.create_relation(triple.data)

    async def query_neighborhood(self, node_ids: List[str], depth: int = 2) -> RAGContext:
        """Query node neighborhood for RAG."""
        if not self.backend:
            await self.initialize()

        return await self.backend.get_node_neighborhood(node_ids, depth)

    async def search_concepts(self, query: str, limit: int = 10) -> List[GraphNode]:
        """Search for concepts by text."""
        if not self.backend:
            await self.initialize()

        return await self.backend.search_nodes(query, limit)

    async def clear(self) -> None:
        """Clear the graph."""
        if self.backend:
            await self.backend.clear_graph()
        self._used_ids.clear()  # Clear used IDs tracking


# Global instance
graph_builder = GraphBuilder()
