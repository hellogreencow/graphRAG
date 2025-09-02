#!/usr/bin/env python3
"""
Example usage of GraphRAG system with Plaud AI mindmaps.

This script demonstrates the complete workflow:
1. Parse a mindmap from Plaud AI
2. Build knowledge graph
3. Query with RAG
4. Show results with sources
"""

import asyncio
import json
from pathlib import Path

from mindmap_parser import MindmapParser, create_sample_mindmap
from graph_builder import graph_builder
from rag_orchestrator import rag_orchestrator


async def example_workflow():
    """Complete example workflow."""
    print("🚀 GraphRAG Example Workflow")
    print("=" * 50)

    # Step 1: Create or load a mindmap
    print("\n📝 Step 1: Loading Mindmap")

    # Option A: Use sample mindmap
    print("Using sample injury rehabilitation mindmap...")
    sample_mindmap = create_sample_mindmap()
    print(f"✓ Loaded mindmap: {sample_mindmap.title}")
    print(f"  - {len(sample_mindmap.children)} main topics")

    # Option B: Load from file (uncomment to use)
    # mindmap = MindmapParser.parse_file("your_plaud_export.json", "json")
    # print(f"✓ Loaded from file: {mindmap.title}")

    # Step 2: Build knowledge graph
    print("\n🔗 Step 2: Building Knowledge Graph")

    await graph_builder.build_from_mindmap(sample_mindmap)
    print("✓ Knowledge graph built successfully")

    # Show some graph statistics
    if hasattr(graph_builder.backend, 'graph'):
        graph = graph_builder.backend.graph
        print(f"  - {len(graph.nodes)} nodes created")
        print(f"  - {len(graph.edges)} relationships created")

    # Step 3: Query examples
    print("\n❓ Step 3: Querying with RAG")

    queries = [
        "What are the key principles of load management in injury rehab?",
        "How does acute:chronic ratio help prevent injuries?",
        "What role does sleep play in recovery?",
        "What are some evidence-based recovery strategies?"
    ]

    for i, query in enumerate(queries, 1):
        print(f"\n--- Query {i}: {query} ---")

        try:
            result = await rag_orchestrator.query(query)

            print("Answer:", result.answer[:200] + "..." if len(result.answer) > 200 else result.answer)

            if result.confidence_score:
                print(".2f")

            if result.sources:
                print(f"Sources: {len(result.sources)} found")
                for source in result.sources[:2]:  # Show first 2
                    print(f"  - {source}")

        except Exception as e:
            print(f"Error: {e}")

    # Step 4: Direct concept search
    print("\n🔍 Step 4: Concept Search")

    search_terms = ["sleep", "load", "recovery"]
    for term in search_terms:
        print(f"\nSearching for '{term}':")
        try:
            concepts = await graph_builder.search_concepts(term, limit=3)
            for concept in concepts:
                title = concept.properties.get('title', 'Unknown')
                summary = concept.properties.get('summary', '')
                print(f"  - {title}: {summary[:50]}..." if summary else f"  - {title}")
        except Exception as e:
            print(f"  Error: {e}")

    print("\n" + "=" * 50)
    print("✅ Example workflow completed!")
    print("\n💡 Next steps:")
    print("  - Export your Plaud AI summaries as JSON")
    print("  - Use 'python main.py load-mindmap your_file.json'")
    print("  - Start querying with 'python main.py query \"your question\"'")


async def create_plaud_example():
    """Create an example that mimics Plaud AI export format."""
    print("\n📄 Creating Plaud AI-style example...")

    # This mimics what Plaud AI might export
    plaud_mindmap = {
        "id": "plaud_summary_001",
        "title": "AI Sports Technology Discussion",
        "summary": "Key insights from discussion on AI in sports technology",
        "created_at": "2024-01-15T10:30:00Z",
        "children": [
            {
                "id": "ai_coaching",
                "title": "AI-Powered Coaching",
                "summary": "How AI is transforming coaching and training",
                "tags": ["AI", "coaching", "training"],
                "children": [
                    {
                        "id": "performance_analysis",
                        "title": "Real-time Performance Analysis",
                        "summary": "AI systems analyzing athlete performance in real-time",
                        "links": ["https://example.com/ai-performance"]
                    },
                    {
                        "id": "injury_prediction",
                        "title": "Injury Prediction Models",
                        "summary": "Machine learning models predicting injury risk",
                        "links": ["https://example.com/injury-prediction"]
                    }
                ]
            },
            {
                "id": "wearable_tech",
                "title": "Wearable Technology Integration",
                "summary": "Integration of AI with wearable sensors",
                "tags": ["wearables", "sensors", "IoT"],
                "children": [
                    {
                        "id": "biometric_monitoring",
                        "title": "Biometric Data Monitoring",
                        "summary": "Continuous monitoring of athlete biometrics"
                    }
                ]
            }
        ]
    }

    # Save as JSON file
    output_path = Path("plaud_example.json")
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(plaud_mindmap, f, indent=2, ensure_ascii=False)

    print(f"✓ Created example Plaud export: {output_path}")

    # Parse and load it
    parsed = MindmapParser.parse_file(output_path, "json")
    await graph_builder.build_from_mindmap(parsed)

    print("✓ Loaded Plaud-style mindmap into graph")

    # Test query
    result = await rag_orchestrator.query("How is AI changing sports coaching?")
    print(f"\nQuery result: {result.answer[:150]}...")


def print_usage_guide():
    """Print a quick usage guide."""
    print("""
🎯 GraphRAG Usage Guide
=======================

1. SETUP
   pip install -r requirements.txt
   # Optional: Set API keys in .env

2. LOAD DATA
   # Use sample data
   python main.py load-sample

   # Load your Plaud export
   python main.py load-mindmap your_summary.json

3. QUERY
   python main.py query "Your question here"
   python main.py query "Question" --show-sources --show-context

4. EXPLORE
   python main.py search-concepts "keyword"
   python main.py show-stats

5. MAINTENANCE
   python main.py clear-graph  # Start fresh

📚 File Formats Supported:
   - JSON (Plaud AI export)
   - OPML (Mind mapping tools)
   - Markdown (Outline format)

🔧 Configuration:
   - Edit .env for API keys and settings
   - Set USE_LOCAL_GRAPH=true for NetworkX (default)
   - Set USE_LOCAL_GRAPH=false for Neo4j
""")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "example":
            asyncio.run(example_workflow())
        elif command == "plaud":
            asyncio.run(create_plaud_example())
        elif command == "guide":
            print_usage_guide()
        else:
            print("Usage: python example_usage.py [example|plaud|guide]")
    else:
        print("Running full example workflow...")
        asyncio.run(example_workflow())
