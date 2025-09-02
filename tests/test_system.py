#!/usr/bin/env python3
"""
Simple test script for GraphRAG system
"""
import asyncio
from mindmap_parser import MindmapParser
from graph_builder import graph_builder

async def test_system():
    print("🚀 Testing GraphRAG System")
    print("=" * 50)
    
    # Load your Plaud AI file
    print("📂 Loading Plaud AI mindmap...")
    try:
        mindmap = MindmapParser.parse_file(
            '08-19_Strategy_Workshop_Vision_Pro_“God_Mode”_Predictive_Thinking_Tool_Premium_GTM_Latency_Gesture_UX.md', 
            'md'
        )
        print(f"✅ Parsed: {len(mindmap.children)} main sections")
        
        # Build graph
        print("🔗 Building knowledge graph...")
        await graph_builder.build_from_mindmap(mindmap)
        print("✅ Graph built successfully")
        
        # Check graph contents
        if hasattr(graph_builder.backend, 'graph'):
            graph = graph_builder.backend.graph
            print(f"📊 Graph contains {len(graph.nodes)} nodes and {len(graph.edges)} relationships")
            
            # Show some sample content
            print("\n📝 Sample content from your mindmap:")
            count = 0
            for node_id, node_data in list(graph.nodes(data=True))[:10]:
                title = node_data.get('title', '')
                if title and len(title) > 10:  # Skip very short titles
                    print(f"  • {title[:80]}...")
                    count += 1
                    if count >= 5:
                        break
        
        print("\n✅ System is working! Your Plaud AI data has been loaded.")
        print("\n💡 Next steps:")
        print("  1. Add API keys to .env for full RAG functionality")
        print("  2. Use: python3 main.py query 'your question here'")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_system())
