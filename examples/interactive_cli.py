#!/usr/bin/env python3
"""
Interactive CLI for GraphRAG - Nice interface for questions and file uploads
"""
import asyncio
import os
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt, Confirm
from rich.progress import Progress, SpinnerColumn, TextColumn

from mindmap_parser import MindmapParser
from graph_builder import graph_builder
from rag_orchestrator import rag_orchestrator

console = Console()

class GraphRAG_CLI:
    def __init__(self):
        self.mindmap_loaded = False
        self.current_file = None
        
    async def load_mindmap(self, file_path):
        """Load a mindmap file with nice progress display"""
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Loading mindmap...", total=100)
            
            try:
                # Parse the mindmap
                progress.update(task, description="Parsing mindmap file...")
                mindmap = MindmapParser.parse_file(file_path, 'md')
                progress.update(task, advance=30)
                
                # Build knowledge graph
                progress.update(task, description="Building knowledge graph...")
                await graph_builder.build_from_mindmap(mindmap)
                progress.update(task, advance=60)
                
                # Verify graph
                if hasattr(graph_builder.backend, 'graph'):
                    graph = graph_builder.backend.graph
                    nodes_count = len(graph.nodes)
                    edges_count = len(graph.edges)
                    
                    progress.update(task, description=f"Loaded {nodes_count} nodes, {edges_count} relationships", advance=10)
                    
                    self.mindmap_loaded = True
                    self.current_file = file_path
                    
                    console.print(f"\n✅ [green]Successfully loaded:[/green] {Path(file_path).name}")
                    console.print(f"📊 [blue]Knowledge Graph:[/blue] {nodes_count} concepts, {edges_count} connections")
                    
                progress.update(task, advance=100)
                
            except Exception as e:
                console.print(f"\n❌ [red]Error loading mindmap:[/red] {e}")
                return False
                
        return True
    
    async def ask_question(self, question):
        """Ask a question with nice formatting"""
        if not self.mindmap_loaded:
            console.print("❌ [red]No mindmap loaded. Use 'load' command first.[/red]")
            return
            
        console.print(f"\n🤔 [bold blue]Question:[/bold blue] {question}")
        
        with console.status("[bold green]Thinking...", spinner="dots"):
            try:
                result = await rag_orchestrator.query(question)
                
                # Display answer
                answer_panel = Panel(
                    result.answer,
                    title="💡 Answer",
                    border_style="green",
                    padding=(1, 2)
                )
                console.print(answer_panel)
                
                # Display confidence and sources
                if result.confidence_score:
                    confidence_color = "green" if result.confidence_score > 0.7 else "yellow"
                    console.print(f"🎯 [bold {confidence_color}]Confidence:[/bold {confidence_color}] {result.confidence_score:.1%}")
                
                if result.sources:
                    sources_text = "\n".join(f"• {source}" for source in result.sources[:3])
                    sources_panel = Panel(
                        sources_text,
                        title="📚 Sources",
                        border_style="blue",
                        padding=(1, 2)
                    )
                    console.print(sources_panel)
                    
            except Exception as e:
                console.print(f"❌ [red]Error:[/red] {e}")
    
    def search_concepts(self, query):
        """Search for concepts with nice display"""
        if not self.mindmap_loaded:
            console.print("❌ [red]No mindmap loaded. Use 'load' command first.[/red]")
            return
            
        console.print(f"\n🔍 [bold blue]Searching for:[/bold blue] '{query}'")
        
        async def do_search():
            try:
                results = await graph_builder.search_concepts(query, limit=10)
                
                if not results:
                    console.print("❌ [yellow]No matches found.[/yellow]")
                    return
                
                console.print(f"✅ [green]Found {len(results)} matches:[/green]")
                
                for i, result in enumerate(results, 1):
                    title = result.properties.get('title', 'Unknown')
                    summary = result.properties.get('summary', '')
                    
                    result_text = f"{i}. {title}"
                    if summary:
                        result_text += f"\n   {summary[:100]}{'...' if len(summary) > 100 else ''}"
                    
                    console.print(f"📄 {result_text}\n")
                    
            except Exception as e:
                console.print(f"❌ [red]Search error:[/red] {e}")
        
        asyncio.run(do_search())
    
    def show_stats(self):
        """Show graph statistics"""
        if not self.mindmap_loaded:
            console.print("❌ [red]No mindmap loaded. Use 'load' command first.[/red]")
            return
            
        if hasattr(graph_builder.backend, 'graph'):
            graph = graph_builder.backend.graph
            nodes_count = len(graph.nodes)
            edges_count = len(graph.edges)
            
            stats_panel = Panel(
                f"📊 Nodes: {nodes_count}\n🔗 Relationships: {edges_count}\n📁 Current file: {self.current_file or 'None'}",
                title="📈 Graph Statistics",
                border_style="cyan",
                padding=(1, 2)
            )
            console.print(stats_panel)
        else:
            console.print("❌ [red]Graph not available.[/red]")
    
    def show_help(self):
        """Show help information"""
        help_text = """
🎯 GraphRAG Interactive CLI

📋 COMMANDS:
  load <file>     Load a mindmap file (.md)
  ask <question>  Ask a question (requires loaded mindmap)
  search <term>   Search for concepts
  stats           Show graph statistics
  clear           Clear current mindmap
  help            Show this help
  quit            Exit the CLI

📄 FILE FORMATS:
  • Markdown (.md) - Plaud AI exports
  • JSON (.json) - Structured mindmaps
  • OPML (.opml) - Outline format

💡 EXAMPLES:
  load workshop.md
  ask What is God Mode?
  search latency
  stats

🔧 TIPS:
  • Load a mindmap first before asking questions
  • Use tab completion for file names
  • Questions work best with your mindmap content
        """
        
        help_panel = Panel(
            help_text,
            title="🎯 GraphRAG CLI Help",
            border_style="yellow",
            padding=(1, 2)
        )
        console.print(help_panel)
    
    async def run_interactive(self):
        """Run the interactive CLI"""
        console.print("\n🚀 [bold green]Welcome to GraphRAG Interactive CLI![/bold green]")
        console.print("Type 'help' for commands or 'quit' to exit.\n")
        
        while True:
            try:
                # Get user input
                user_input = Prompt.ask("GraphRAG").strip()
                
                if not user_input:
                    continue
                    
                parts = user_input.split()
                command = parts[0].lower()
                args = parts[1:] if len(parts) > 1 else []
                
                # Process commands
                if command == 'quit' or command == 'exit':
                    console.print("👋 [yellow]Goodbye![/yellow]")
                    break
                    
                elif command == 'help':
                    self.show_help()
                    
                elif command == 'load':
                    if not args:
                        console.print("❌ [red]Usage: load <filename>[/red]")
                        continue
                    
                    file_path = args[0]
                    if not os.path.exists(file_path):
                        # Try to find .md files
                        md_files = list(Path('.').glob('*.md'))
                        if file_path + '.md' in [f.name for f in md_files]:
                            file_path += '.md'
                        else:
                            console.print(f"❌ [red]File not found: {file_path}[/red]")
                            if md_files:
                                console.print("📁 Available .md files:")
                                for f in md_files:
                                    console.print(f"   • {f.name}")
                            continue
                    
                    await self.load_mindmap(file_path)
                    
                elif command == 'ask':
                    if not args:
                        console.print("❌ [red]Usage: ask <your question>[/red]")
                        continue
                    
                    question = ' '.join(args)
                    await self.ask_question(question)
                    
                elif command == 'search':
                    if not args:
                        console.print("❌ [red]Usage: search <term>[/red]")
                        continue
                    
                    query = ' '.join(args)
                    self.search_concepts(query)
                    
                elif command == 'stats':
                    self.show_stats()
                    
                elif command == 'clear':
                    self.mindmap_loaded = False
                    self.current_file = None
                    console.print("🧹 [yellow]Mindmap cleared. Load a new one to continue.[/yellow]")
                    
                else:
                    console.print(f"❌ [red]Unknown command: {command}[/red]")
                    console.print("💡 Type 'help' for available commands.")
                    
            except KeyboardInterrupt:
                console.print("\n👋 [yellow]Goodbye![/yellow]")
                break
            except Exception as e:
                console.print(f"❌ [red]Error:[/red] {e}")

def main():
    cli = GraphRAG_CLI()
    asyncio.run(cli.run_interactive())

if __name__ == "__main__":
    main()
