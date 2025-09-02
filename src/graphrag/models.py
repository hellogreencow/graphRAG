"""Data models for GraphRAG system."""
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum


class NodeType(str, Enum):
    """Types of nodes in the knowledge graph."""
    CONCEPT = "Concept"
    PERSON = "Person"
    ORGANIZATION = "Organization"
    EVENT = "Event"
    EVIDENCE = "Evidence"


class RelationType(str, Enum):
    """Types of relationships between nodes."""
    SUBTOPIC_OF = "SUBTOPIC_OF"
    RELATES_TO = "RELATES_TO"
    SUPPORTED_BY = "SUPPORTED_BY"
    CONTRADICTED_BY = "CONTRADICTED_BY"
    CAUSES = "CAUSES"
    PART_OF = "PART_OF"


class MindmapNode(BaseModel):
    """Represents a node in a mindmap structure."""
    id: str
    title: str
    text: Optional[str] = None
    summary: Optional[str] = None
    notes: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    links: List[str] = Field(default_factory=list)
    source_url: Optional[str] = None
    created_at: Optional[datetime] = None
    children: List['MindmapNode'] = Field(default_factory=list)

    class Config:
        allow_population_by_field_name = True


class GraphNode(BaseModel):
    """Represents a node in the knowledge graph."""
    id: str
    label: NodeType
    properties: Dict[str, Any] = Field(default_factory=dict)


class GraphRelation(BaseModel):
    """Represents a relationship between nodes in the knowledge graph."""
    source_id: str
    target_id: str
    type: RelationType
    properties: Dict[str, Any] = Field(default_factory=dict)


class Triple(BaseModel):
    """Represents a triple (node or relationship) in the graph."""
    type: str  # "node" or "relation"
    data: Union[GraphNode, GraphRelation]


class RAGContext(BaseModel):
    """Context retrieved from the graph for RAG."""
    nodes: List[GraphNode] = Field(default_factory=list)
    relations: List[GraphRelation] = Field(default_factory=list)
    evidence: List[GraphNode] = Field(default_factory=list)


class QueryResult(BaseModel):
    """Result of a RAG query."""
    answer: str
    context_used: RAGContext
    confidence_score: Optional[float] = None
    sources: List[str] = Field(default_factory=list)


# Update forward references
MindmapNode.update_forward_refs()
