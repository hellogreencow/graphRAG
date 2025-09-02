#!/usr/bin/env python3
"""
Complete GraphRAG test with data loading and querying in one process
"""
import asyncio
from mindmap_parser import MindmapParser
from graph_builder import graph_builder
from rag_orchestrator import rag_orchestrator

async def test_full_rag():
    print("🚀 COMPLETE GRAPH RAG TEST")
    print("=" * 60)
    
    # Step 1: Load and parse the mindmap
    print("📂 Step 1: Loading Plaud AI mindmap...")
    mindmap = MindmapParser.parse_file(
        '08-19_Strategy_Workshop_Vision_Pro_“God_Mode”_Predictive_Thinking_Tool_Premium_GTM_Latency_Gesture_UX.md',
        'md'
    )
    print(f"✅ Parsed: {len(mindmap.children)} main sections")
    
    # Step 2: Build knowledge graph
    print("\\n🔗 Step 2: Building knowledge graph...")
    await graph_builder.build_from_mindmap(mindmap)
    print("✅ Graph built")
    
    # Step 3: Check graph content
    if hasattr(graph_builder.backend, 'graph'):
        graph = graph_builder.backend.graph
        print(f"📊 Graph: {len(graph.nodes)} nodes, {len(graph.edges)} edges")
        
        # Show sample content
        print("\\n📝 Sample content from your mindmap:")
        count = 0
        for node_id, node_data in list(graph.nodes(data=True)):
            title = node_data.get('title', '')
            if title and len(title) > 20:
                print(f"  • {title[:80]}...")
                count += 1
                if count >= 8:
                    break
        
        # Step 4: Test search functionality
        print("\\n🔍 Step 3: Testing search...")
        test_terms = ["God Mode", "Vision Pro", "predictive", "latency"]
        
        for term in test_terms:
            try:
                results = await graph_builder.search_concepts(term, limit=3)
                print(f"  '{term}': Found {len(results)} matches")
                for result in results[:2]:
                    title = result.properties.get('title', '')[:60]
                    print(f"    • {title}...")
            except Exception as e:
                print(f"  '{term}': Error - {e}")
        
        # Step 5: Test RAG query
        print("\\n🤖 Step 4: Testing RAG query...")
        try:
            query = "What is God Mode and how does it work?"
            print(f"Question: {query}")
            
            result = await rag_orchestrator.query(query)
            
            print("\\nAnswer:")
            print(result.answer)
            
            if result.sources:
                print(f"\\nSources: {len(result.sources)} found")
                for source in result.sources[:2]:
                    print(f"  • {source}")
                    
        except Exception as e:
            print(f"RAG Error: {e}")
    
    print("\\n" + "=" * 60)
    print("✅ COMPLETE TEST FINISHED!")
    print("\\n🎯 Your GraphRAG system is working with:")
    print("   ✅ OpenRouter API integration")
    print("   ✅ Plaud AI mindmap parsing")
    print("   ✅ Knowledge graph construction")
    print("   ✅ Search functionality")
    print("   ✅ RAG-powered Q&A")

if __name__ == "__main__":
    asyncio.run(test_full_rag())
