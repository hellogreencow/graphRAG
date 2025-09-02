"""RAG orchestration system for graph-based retrieval."""
import asyncio
import re
from typing import Dict, List, Optional, Any, Union
from abc import ABC, abstractmethod
import logging

import openai
from anthropic import AsyncAnthropic
import voyageai

from models import GraphNode, GraphRelation, RAGContext, QueryResult, NodeType
from graph_builder import graph_builder
from config import settings

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    async def generate(self, prompt: str, **kwargs) -> str:
        """Generate text from prompt."""
        pass

    @abstractmethod
    async def extract_entities(self, text: str) -> List[str]:
        """Extract entities/concepts from text."""
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI GPT provider (supports OpenRouter)."""

    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        # Check if this is an OpenRouter key (starts with sk-or-v1)
        if api_key.startswith("sk-or-v1"):
            # Use OpenRouter base URL
            self.client = openai.AsyncOpenAI(
                api_key=api_key,
                base_url="https://openrouter.ai/api/v1"
            )
        else:
            # Use standard OpenAI
            self.client = openai.AsyncOpenAI(api_key=api_key)
        self.model = model

    async def generate(self, prompt: str, **kwargs) -> str:
        """Generate text using OpenAI."""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=kwargs.get('max_tokens', 1000),
                temperature=kwargs.get('temperature', 0.7)
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI generation failed: {e}")
            return f"Error: {str(e)}"

    async def extract_entities(self, text: str) -> List[str]:
        """Extract entities using OpenAI."""
        prompt = f"""
        Extract key concepts, entities, and important terms from the following text.
        Return them as a comma-separated list. Focus on nouns and noun phrases that
        could be used as search terms in a knowledge graph.

        Text: {text}

        Entities:"""

        response = await self.generate(prompt, max_tokens=200, temperature=0.1)
        # Simple parsing of comma-separated entities
        entities = [e.strip() for e in response.split(',') if e.strip()]
        return entities[:10]  # Limit to top 10


class AnthropicProvider(LLMProvider):
    """Anthropic Claude provider."""

    def __init__(self, api_key: str, model: str = "claude-3-haiku-20240307"):
        self.client = AsyncAnthropic(api_key=api_key)
        self.model = model

    async def generate(self, prompt: str, **kwargs) -> str:
        """Generate text using Anthropic."""
        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=kwargs.get('max_tokens', 1000),
                temperature=kwargs.get('temperature', 0.7),
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except Exception as e:
            logger.error(f"Anthropic generation failed: {e}")
            return f"Error: {str(e)}"

    async def extract_entities(self, text: str) -> List[str]:
        """Extract entities using Anthropic."""
        prompt = f"""
        Extract key concepts, entities, and important terms from the following text.
        Return them as a comma-separated list. Focus on nouns and noun phrases that
        could be used as search terms in a knowledge graph.

        Text: {text}

        Entities:"""

        response = await self.generate(prompt, max_tokens=200, temperature=0.1)
        entities = [e.strip() for e in response.split(',') if e.strip()]
        return entities[:10]


class VoyageEmbeddings:
    """Voyage AI embeddings provider."""

    def __init__(self, api_key: str, model: str = "voyage-large-2-instruct"):
        self.client = voyageai.Client(api_key=api_key)
        self.model = model

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for texts."""
        try:
            response = self.client.embed(texts, model=self.model)
            return response.embeddings
        except Exception as e:
            logger.error(f"Voyage embedding failed: {e}")
            return [[0.0] * 1024] * len(texts)  # Return zero vectors on error


class RAGOrchestrator:
    """Main RAG orchestration system."""

    def __init__(self):
        self.llm_provider: Optional[LLMProvider] = None
        self.embedding_provider: Optional[VoyageEmbeddings] = None
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize LLM and embedding providers."""
        if self._initialized:
            return

        # Initialize LLM provider
        if settings.openrouter_api_key:
            # Use OpenRouter (can route to various models)
            if "claude" in settings.openrouter_model.lower():
                self.llm_provider = AnthropicProvider(
                    settings.openrouter_api_key,
                    settings.openrouter_model
                )
            else:
                self.llm_provider = OpenAIProvider(
                    settings.openrouter_api_key,
                    settings.openrouter_model
                )
        else:
            logger.warning("No LLM API key provided, using mock responses")
            self.llm_provider = MockLLMProvider()

        # Initialize embedding provider
        if settings.voyage_api_key:
            self.embedding_provider = VoyageEmbeddings(
                settings.voyage_api_key,
                settings.voyage_model
            )
        else:
            logger.warning("No embedding API key provided")

        self._initialized = True

    async def query(self, question: str) -> QueryResult:
        """Execute RAG query."""
        await self.initialize()

        # Step 1: Extract candidate entities/concepts from question
        entities = await self.llm_provider.extract_entities(question)
        logger.info(f"Extracted entities: {entities}")

        # Step 2: Search graph for relevant nodes
        candidate_nodes = []
        for entity in entities:
            nodes = await graph_builder.search_concepts(entity, limit=5)
            candidate_nodes.extend(nodes)

        # Remove duplicates
        seen_ids = set()
        unique_nodes = []
        for node in candidate_nodes:
            if node.id not in seen_ids:
                seen_ids.add(node.id)
                unique_nodes.append(node)

        if not unique_nodes:
            return QueryResult(
                answer="No relevant information found in the knowledge graph.",
                context_used=RAGContext(),
                confidence_score=0.0
            )

        # Step 3: Get neighborhood context
        node_ids = [node.id for node in unique_nodes[:10]]  # Limit to top 10
        context = await graph_builder.query_neighborhood(
            node_ids,
            depth=settings.graph_depth
        )

        # Step 4: Build context text
        context_text = self._build_context_text(context)

        # Step 5: Generate answer
        prompt = f"""
        Based on the following knowledge from the graph, answer the question.
        Use the provided context to support your answer with specific references.

        Question: {question}

        Knowledge Context:
        {context_text}

        Answer:"""

        answer = await self.llm_provider.generate(
            prompt,
            max_tokens=1000,
            temperature=0.3
        )

        # Extract sources
        sources = []
        for node in context.nodes + context.evidence:
            if node.properties.get('source_url'):
                sources.append(node.properties['source_url'])

        return QueryResult(
            answer=answer,
            context_used=context,
            confidence_score=self._calculate_confidence(context),
            sources=list(set(sources))
        )

    def _build_context_text(self, context: RAGContext) -> str:
        """Build readable context text from graph context."""
        lines = []

        # Add concept nodes
        for node in context.nodes[:settings.max_context_nodes]:
            title = node.properties.get('title', 'Unknown')
            summary = node.properties.get('summary', '')
            tags = node.properties.get('tags', [])

            node_text = f"- {title}"
            if summary:
                node_text += f": {summary}"
            if tags:
                node_text += f" [Tags: {', '.join(tags)}]"

            lines.append(node_text)

        # Add evidence/sources
        for evidence in context.evidence[:settings.max_evidence_nodes]:
            url = evidence.properties.get('source_url')
            if url:
                lines.append(f"[Source] {url}")

        return "\n".join(lines)

    def _calculate_confidence(self, context: RAGContext) -> float:
        """Calculate confidence score based on context richness."""
        node_count = len(context.nodes)
        evidence_count = len(context.evidence)
        relation_count = len(context.relations)

        # Simple scoring based on content richness
        score = min(1.0, (node_count * 0.1 + evidence_count * 0.3 + relation_count * 0.05))
        return score

    async def add_mindmap_context(self, mindmap_path: str, format_type: Optional[str] = None) -> None:
        """Add mindmap to the knowledge graph."""
        from mindmap_parser import MindmapParser

        # Parse mindmap
        mindmap = MindmapParser.parse_file(mindmap_path, format_type)

        # Build graph
        await graph_builder.build_from_mindmap(mindmap)

        logger.info(f"Added mindmap to graph: {mindmap.title}")


class MockLLMProvider(LLMProvider):
    """Mock LLM provider for testing without API keys."""

    async def generate(self, prompt: str, **kwargs) -> str:
        """Mock text generation."""
        return f"Mock response to: {prompt[:50]}..."

    async def extract_entities(self, text: str) -> List[str]:
        """Mock entity extraction."""
        # Simple keyword extraction
        words = re.findall(r'\b\w+\b', text.lower())
        return list(set(words))[:5]


# Global instance
rag_orchestrator = RAGOrchestrator()
