#!/usr/bin/env python3
"""
Test search functionality with loaded data
"""
import asyncio
from mindmap_parser import MindmapParser
from graph_builder import graph_builder
from rag_orchestrator import rag_orchestrator

async def test_search():
    print("🔍 TESTING SEARCH FUNCTIONALITY")
    print("=" * 50)
    
    # Load the mindmap
    print("📂 Loading your Plaud AI mindmap...")
    mindmap = MindmapParser.parse_file(
        '08-19_Strategy_Workshop_Vision_Pro_“God_Mode”_Predictive_Thinking_Tool_Premium_GTM_Latency_Gesture_UX.md', 
        'md'
    )
    print(f"✅ Parsed: {len(mindmap.children)} main sections")
    
    # Build graph
    print("🔗 Building knowledge graph...")
    await graph_builder.build_from_mindmap(mindmap)
    print("✅ Graph built")
    
    # Check graph contents
    if hasattr(graph_builder.backend, 'graph'):
        graph = graph_builder.backend.graph
        print(f"📊 Graph: {len(graph.nodes)} nodes, {len(graph.edges)} edges")
        
        # Show sample content
        print("\n📝 Sample content from your mindmap:")
        count = 0
        for node_id, node_data in list(graph.nodes(data=True)):
            title = node_data.get('title', '')
            if title and len(title) > 20:  # Skip very short titles
                print(f"  • {title[:70]}...")
                count += 1
                if count >= 8:
                    break
        
        # Test search
        print("\n🔍 TESTING SEARCH:")
        test_terms = ["Vision", "God", "Mode", "Premium", "Latency"]
        
        for term in test_terms:
            try:
                results = await graph_builder.search_concepts(term, limit=3)
                print(f"  '{term}': Found {len(results)} matches")
                for result in results[:2]:
                    title = result.properties.get('title', '')[:50]
                    print(f"    • {title}...")
            except Exception as e:
                print(f"  '{term}': Error - {e}")
    
    print("\n✅ Test complete!")

if __name__ == "__main__":
    asyncio.run(test_search())
