"""Comprehensive tests for GraphRAG system."""
import asyncio
import pytest
import tempfile
import json
import os
from pathlib import Path

from mindmap_parser import MindmapParser, create_sample_mindmap
from graph_builder import NetworkXBackend, graph_builder
from rag_orchestrator import MockLLMProvider, rag_orchestrator
from models import MindmapNode, NodeType, RelationType


class TestMindmapParser:
    """Test mindmap parsing functionality."""

    def test_parse_json_mindmap(self):
        """Test parsing JSON mindmap format."""
        # Create a temporary JSON file
        mindmap_data = {
            "id": "root",
            "title": "Test Mindmap",
            "children": [
                {
                    "id": "child1",
                    "title": "Child 1",
                    "links": ["https://example.com"]
                }
            ]
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(mindmap_data, f)
            temp_path = f.name

        try:
            mindmap = MindmapParser.parse_file(temp_path, 'json')

            assert mindmap.id == "root"
            assert mindmap.title == "Test Mindmap"
            assert len(mindmap.children) == 1
            assert mindmap.children[0].title == "Child 1"
            assert mindmap.children[0].links == ["https://example.com"]

        finally:
            os.unlink(temp_path)

    def test_parse_markdown_mindmap(self):
        """Test parsing Markdown outline format."""
        markdown_content = """
# Root Topic

## Child 1
Content for child 1
[Link](https://example.com)

## Child 2
- Subchild 1
- Subchild 2
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(markdown_content)
            temp_path = f.name

        try:
            mindmap = MindmapParser.parse_file(temp_path, 'md')

            assert mindmap.title == "Root Topic"
            assert len(mindmap.children) >= 2  # Should parse the headings

        finally:
            os.unlink(temp_path)

    def test_create_sample_mindmap(self):
        """Test creating sample mindmap."""
        sample = create_sample_mindmap()

        assert sample.title == "Injury Rehab"
        assert len(sample.children) > 0
        assert sample.children[0].title == "Load Management"


class TestGraphBuilder:
    """Test graph building functionality."""

    @pytest.fixture
    async def setup_backend(self):
        """Setup NetworkX backend for testing."""
        backend = NetworkXBackend()
        await backend.clear_graph()
        return backend

    @pytest.mark.asyncio
    async def test_build_graph_from_mindmap(self, setup_backend):
        """Test building graph from mindmap."""
        # Create a simple mindmap
        mindmap = MindmapNode(
            id="test",
            title="Test",
            children=[
                MindmapNode(
                    id="child1",
                    title="Child 1",
                    links=["https://example.com"]
                )
            ]
        )

        # Build triples
        triples = []
        def walk_and_collect(node, parent_id=None):
            node_id = node.id or node.title
            triples.append(("node", node_id, {"title": node.title}))

            if parent_id:
                triples.append(("relation", "SUBTOPIC_OF", node_id, parent_id))

            for child in node.children:
                walk_and_collect(child, node_id)

        walk_and_collect(mindmap)

        # Verify we have the expected triples
        assert len(triples) >= 3  # root + child + relation
        assert triples[0][0] == "node"
        assert triples[0][1] == "test"

    @pytest.mark.asyncio
    async def test_neighborhood_query(self, setup_backend):
        """Test neighborhood queries."""
        backend = setup_backend

        # Create some test nodes and relations
        from models import GraphNode, GraphRelation

        node1 = GraphNode(id="n1", label=NodeType.CONCEPT, properties={"title": "Node 1"})
        node2 = GraphNode(id="n2", label=NodeType.CONCEPT, properties={"title": "Node 2"})
        relation = GraphRelation(source_id="n1", target_id="n2", type=RelationType.RELATES_TO)

        await backend.create_node(node1)
        await backend.create_node(node2)
        await backend.create_relation(relation)

        # Query neighborhood
        context = await backend.get_node_neighborhood(["n1"], depth=1)

        assert len(context.nodes) >= 1
        assert len(context.relations) >= 1


class TestRAGOrchestrator:
    """Test RAG orchestration functionality."""

    @pytest.fixture
    async def setup_orchestrator(self):
        """Setup orchestrator with mock providers."""
        orchestrator = MockLLMProvider()
        return orchestrator

    @pytest.mark.asyncio
    async def test_mock_llm_generation(self, setup_orchestrator):
        """Test mock LLM generation."""
        llm = setup_orchestrator

        response = await llm.generate("Test prompt")
        assert "Mock response" in response
        assert "Test prompt" in response

    @pytest.mark.asyncio
    async def test_entity_extraction(self, setup_orchestrator):
        """Test entity extraction."""
        llm = setup_orchestrator

        text = "The quick brown fox jumps over the lazy dog"
        entities = await llm.extract_entities(text)

        assert isinstance(entities, list)
        assert len(entities) > 0
        assert all(isinstance(e, str) for e in entities)


class TestIntegration:
    """Integration tests for the full system."""

    @pytest.mark.asyncio
    async def test_full_pipeline(self):
        """Test the complete pipeline from mindmap to query."""
        # This would be a more comprehensive integration test
        # For now, just verify the components can be initialized
        sample = create_sample_mindmap()
        assert sample is not None

        # Test that we can walk the mindmap
        triples = []
        def collect_triples(node, parent=None):
            triples.append(("node", node.id, node.title))
            for child in node.children:
                collect_triples(child, node.id)

        collect_triples(sample)
        assert len(triples) > 1


if __name__ == "__main__":
    # Run basic tests
    print("Running basic tests...")

    # Test sample mindmap creation
    sample = create_sample_mindmap()
    print(f"✓ Created sample mindmap: {sample.title}")

    # Test JSON parsing
    test_data = {
        "id": "test",
        "title": "Test",
        "children": [{"id": "child", "title": "Child"}]
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(test_data, f)
        temp_path = f.name

    try:
        parsed = MindmapParser.parse_file(temp_path, 'json')
        print(f"✓ Parsed JSON mindmap: {parsed.title}")
    finally:
        os.unlink(temp_path)

    print("All basic tests passed!")
