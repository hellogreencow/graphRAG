#!/usr/bin/env python3
"""
GraphRAG - Unified CLI for Graph-based Retrieval Augmented Generation
A powerful tool for querying mindmap knowledge bases with AI assistance.
"""

import asyncio
import os
import sys
from pathlib import Path
from typing import Optional, List
import typer
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt, Confirm
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.markdown import Markdown
from rich.columns import Columns

# Import our modules
from .mindmap_parser import MindmapParser, create_sample_mindmap
from .graph_builder import graph_builder
from .rag_orchestrator import rag_orchestrator
from .config import settings
from .models import NodeType

# Initialize Rich console
console = Console()

# Create Typer app
app = typer.Typer(
    name="graphrag",
    help="GraphRAG - Query mindmap knowledge bases with AI assistance",
    add_completion=False,
    rich_markup_mode=None  # Disable rich markup to avoid compatibility issues
)

# Global CLI state
class GraphRAG_CLI:
    def __init__(self):
        self.mindmap_loaded = False
        self.current_file = None
        self.last_query = None
        self.last_answer = None

    async def load_mindmap(self, file_path: str, format_type: Optional[str] = None, show_progress: bool = True):
        """Load a mindmap file with optional progress display"""
        if show_progress:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                task = progress.add_task("Loading mindmap...", total=100)

                try:
                    # Initialize graph builder if needed
                    if not graph_builder.backend:
                        await graph_builder.initialize()
                        progress.update(task, advance=10)

                    # Parse the mindmap
                    progress.update(task, description="Parsing mindmap file...")
                    mindmap = MindmapParser.parse_file(file_path, format_type)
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
        else:
            # Silent loading for programmatic use
            try:
                if not graph_builder.backend:
                    await graph_builder.initialize()
                mindmap = MindmapParser.parse_file(file_path, format_type)
                await graph_builder.build_from_mindmap(mindmap)
                self.mindmap_loaded = True
                self.current_file = file_path
                return True
            except Exception as e:
                console.print(f"❌ [red]Error loading mindmap:[/red] {e}")
                return False

        return True

    async def ask_question(self, question: str, show_context: bool = False, show_sources: bool = False):
        """Ask a question with nice formatting"""
        # Initialize components if needed
        try:
            if not graph_builder.backend:
                await graph_builder.initialize()
        except Exception:
            pass  # Backend might already be initialized

        try:
            if not rag_orchestrator._initialized:
                await rag_orchestrator.initialize()
        except Exception:
            pass  # Orchestrator might already be initialized

        # Check if graph has data
        try:
            if hasattr(graph_builder.backend, 'graph'):
                graph = graph_builder.backend.graph
                if len(graph.nodes) == 0:
                    console.print("❌ [red]No mindmap loaded. Use 'load' or 'load-sample' command first.[/red]")
                    return
            else:
                console.print("❌ [red]Graph not available. Use 'load' or 'load-sample' command first.[/red]")
                return
        except Exception:
            console.print("❌ [red]No mindmap loaded. Use 'load' or 'load-sample' command first.[/red]")
            return

        console.print(f"\n🤔 [bold blue]Question:[/bold blue] {question}")

        with console.status("[bold green]Thinking...", spinner="dots"):
            try:
                result = await rag_orchestrator.query(question)

                # Store for potential follow-up
                self.last_query = question
                self.last_answer = result.answer

                # Display answer
                answer_panel = Panel(
                    Markdown(result.answer),
                    title="💡 Answer",
                    border_style="green",
                    padding=(1, 2)
                )
                console.print(answer_panel)

                # Display confidence and sources
                if result.confidence_score:
                    confidence_color = "green" if result.confidence_score > 0.7 else "yellow" if result.confidence_score > 0.4 else "red"
                    console.print(f"🎯 [bold {confidence_color}]Confidence:[/bold {confidence_color}] {result.confidence_score:.1%}")

                if result.sources and show_sources:
                    sources_text = "\n".join(f"• {source}" for source in result.sources[:5])
                    sources_panel = Panel(
                        sources_text,
                        title="📚 Sources",
                        border_style="blue",
                        padding=(1, 2)
                    )
                    console.print(sources_panel)

                if show_context and result.context_used:
                    context_info = f"""
• {len(result.context_used.nodes)} concept nodes
• {len(result.context_used.relations)} relationships
• {len(result.context_used.evidence)} evidence nodes
                    """.strip()
                    context_panel = Panel(
                        context_info,
                        title="🔍 Context Used",
                        border_style="cyan",
                        padding=(1, 2)
                    )
                    console.print(context_panel)

            except Exception as e:
                console.print(f"❌ [red]Error:[/red] {e}")

    async def search_concepts(self, query: str, limit: int = 10):
        """Search for concepts with nice display"""
        # Initialize components if needed
        if not graph_builder.backend:
            await graph_builder.initialize()

        # Check if graph has data
        try:
            if hasattr(graph_builder.backend, 'graph'):
                graph = graph_builder.backend.graph
                if len(graph.nodes) == 0:
                    console.print("❌ [red]No mindmap loaded. Use 'load' or 'load-sample' command first.[/red]")
                    return
            else:
                console.print("❌ [red]Graph not available. Use 'load' or 'load-sample' command first.[/red]")
                return
        except Exception:
            console.print("❌ [red]No mindmap loaded. Use 'load' or 'load-sample' command first.[/red]")
            return

        console.print(f"\n🔍 [bold blue]Searching for:[/bold blue] '{query}'")

        async def do_search():
            try:
                results = await graph_builder.search_concepts(query, limit=limit)

                if not results:
                    console.print("❌ [yellow]No matches found.[/yellow]")
                    return

                console.print(f"✅ [green]Found {len(results)} matches:[/green]")

                # Create table for results
                table = Table(show_header=True, header_style="bold magenta")
                table.add_column("Title", style="cyan", width=40)
                table.add_column("Summary", style="white", width=60)
                table.add_column("Type", style="green", width=15)

                for result in results:
                    title = result.properties.get('title', 'Unknown')
                    summary = result.properties.get('summary', '')
                    node_type = result.label.value

                    # Truncate summary if too long
                    if len(summary) > 55:
                        summary = summary[:52] + "..."

                    table.add_row(title, summary, node_type)

                console.print(table)

            except Exception as e:
                console.print(f"❌ [red]Search error:[/red] {e}")

        asyncio.run(do_search())

    async def show_stats(self):
        """Show detailed graph statistics"""
        # Initialize components if needed
        if not graph_builder.backend:
            await graph_builder.initialize()

        # Check if graph has data
        try:
            if hasattr(graph_builder.backend, 'graph'):
                graph = graph_builder.backend.graph
                if len(graph.nodes) == 0:
                    console.print("❌ [red]No mindmap loaded. Use 'load' or 'load-sample' command first.[/red]")
                    return
            else:
                console.print("❌ [red]Graph not available. Use 'load' or 'load-sample' command first.[/red]")
                return
        except Exception:
            console.print("❌ [red]No mindmap loaded. Use 'load' or 'load-sample' command first.[/red]")
            return

        if hasattr(graph_builder.backend, 'graph'):
            graph = graph_builder.backend.graph
            nodes_count = len(graph.nodes)
            edges_count = len(graph.edges)

            console.print(f"\n📊 [bold green]Knowledge Graph Statistics[/bold green]")
            console.print(f"{'='*60}")

            # Basic stats
            console.print(f"\n🔢 [bold cyan]Overview:[/bold cyan]")
            console.print(f"  📄 Total Nodes: {nodes_count}")
            console.print(f"  🔗 Total Relationships: {edges_count}")
            if self.current_file:
                console.print(f"  📁 Current File: {Path(self.current_file).name}")

            # Node details
            console.print(f"\n🏷️  [bold cyan]Node Details:[/bold cyan]")
            node_table = Table(show_header=True, header_style="bold magenta", box=None)
            node_table.add_column("Node ID", style="cyan", width=30)
            node_table.add_column("Type", style="green", width=15)
            node_table.add_column("Title", style="yellow", width=40)

            for node_id, node_data in list(graph.nodes(data=True))[:10]:  # Show first 10 nodes
                node_type = node_data.get('label', 'Unknown')
                title = node_data.get('title', node_data.get('name', 'Unknown'))[:37]
                node_table.add_row(node_id[:28], node_type, title)

            if len(graph.nodes) > 10:
                node_table.add_row("...", "...", f"... and {len(graph.nodes) - 10} more")
            console.print(node_table)

            # Relationship details
            console.print(f"\n🔗 [bold cyan]Relationship Details:[/bold cyan]")
            if edges_count > 0:
                rel_table = Table(show_header=True, header_style="bold magenta", box=None)
                rel_table.add_column("From", style="cyan", width=25)
                rel_table.add_column("To", style="cyan", width=25)
                rel_table.add_column("Type", style="green", width=20)

                for source, target, edge_data in list(graph.edges(data=True))[:10]:  # Show first 10 relationships
                    rel_type = edge_data.get('type', 'RELATES_TO')
                    source_name = source[:22]
                    target_name = target[:22]
                    rel_table.add_row(source_name, target_name, rel_type)

                if len(graph.edges) > 10:
                    rel_table.add_row("...", "...", f"... and {len(graph.edges) - 10} more")
                console.print(rel_table)
            else:
                console.print("  No relationships found")

            # Node type breakdown
            console.print(f"\n📊 [bold cyan]Node Type Breakdown:[/bold cyan]")
            node_types = {}
            for node_id, node_data in graph.nodes(data=True):
                label = node_data.get('label', 'Unknown')
                node_types[label] = node_types.get(label, 0) + 1

            for node_type, count in sorted(node_types.items()):
                console.print(f"  • {node_type}: {count}")

            # Relationship type breakdown
            console.print(f"\n🔗 [bold cyan]Relationship Type Breakdown:[/bold cyan]")
            rel_types = {}
            for source, target, edge_data in graph.edges(data=True):
                rel_type = edge_data.get('type', 'RELATES_TO')
                rel_types[rel_type] = rel_types.get(rel_type, 0) + 1

            if rel_types:
                for rel_type, count in sorted(rel_types.items()):
                    console.print(f"  • {rel_type}: {count}")
            else:
                console.print("  No relationship types found")

            console.print(f"\n{'='*60}")
        else:
            console.print("❌ [red]Graph not available.[/red]")

    def show_help(self):
        """Show comprehensive help information"""
        console.print("\n🎯 [bold green]GraphRAG CLI Help[/bold green]")
        console.print("=" * 50)

        console.print("\n📋 [bold cyan]Available Commands:[/bold cyan]")

        console.print("\n🗂️  [bold yellow]Data Management:[/bold yellow]")
        console.print("  load <file>     Load a mindmap file (.md, .json, .opml)")
        console.print("  load-sample     Load sample injury rehabilitation mindmap")
        console.print("  clear           Clear current mindmap")

        console.print("\n🤔 [bold yellow]Querying:[/bold yellow]")
        console.print("  ask <question>  Ask questions about your mindmap")
        console.print("  search <term>   Search for concepts in the knowledge graph")

        console.print("\n📊 [bold yellow]Information:[/bold yellow]")
        console.print("  stats           Show knowledge graph statistics")
        console.print("  help            Show this help message")

        console.print("\n🎮 [bold yellow]Interactive Mode:[/bold yellow]")
        console.print("  interactive     Start interactive mode with full UI")

        console.print("\n📄 [bold cyan]Supported File Formats:[/bold cyan]")
        console.print("  • Markdown (.md) - Plaud AI exports (recommended)")
        console.print("  • JSON (.json) - Structured mindmaps")
        console.print("  • OPML (.opml) - Outline format")

        console.print("\n💡 [bold cyan]Examples:[/bold cyan]")
        console.print("  graphrag load workshop.md")
        console.print("  graphrag ask \"What is God Mode?\"")
        console.print("  graphrag search latency")
        console.print("  graphrag stats")

        console.print("\n🚀 [bold cyan]Quick Start:[/bold cyan]")
        console.print("  1. Load your data: graphrag load your_file.md")
        console.print("  2. Ask questions: graphrag ask \"your question here\"")
        console.print("  3. Explore concepts: graphrag search concept_name")
        console.print("  4. View statistics: graphrag stats")

        console.print("\n⚙️  [bold cyan]Configuration:[/bold cyan]")
        console.print("  Configure via .env file:")
        console.print("  • OPENROUTER_API_KEY - For AI queries")
        console.print("  • VOYAGE_API_KEY - For embeddings (optional)")
        console.print("  • NEO4J_URI - Graph database (optional)\n")

    async def run_interactive(self):
        """Run the interactive CLI"""
        console.print("\n🚀 [bold green]Welcome to GraphRAG Interactive Mode![/bold green]")
        console.print("Type 'help' for commands or 'quit' to exit.\n")

        while True:
            try:
                # Get user input with rich prompt
                user_input = Prompt.ask("GraphRAG").strip()

                if not user_input:
                    continue

                parts = user_input.split()
                command = parts[0].lower()
                args = parts[1:] if len(parts) > 1 else []

                # Process commands
                if command in ['quit', 'exit', 'q']:
                    console.print("👋 [yellow]Goodbye![/yellow]")
                    break

                elif command in ['help', 'h', '?']:
                    self.show_help()

                elif command in ['load', 'l']:
                    if not args:
                        console.print("❌ [red]Usage: load <filename>[/red]")
                        console.print("💡 Try: load workshop.md")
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

                elif command in ['ask', 'a', 'query', 'q']:
                    if not args:
                        console.print("❌ [red]Usage: ask <your question>[/red]")
                        console.print("💡 Try: ask What are the key strategies?")
                        continue

                    question = ' '.join(args)
                    await self.ask_question(question, show_sources=True)

                elif command in ['search', 's', 'find', 'f']:
                    if not args:
                        console.print("❌ [red]Usage: search <term>[/red]")
                        console.print("💡 Try: search latency")
                        continue

                    query = ' '.join(args)
                    await self.search_concepts(query)

                elif command in ['stats', 'st', 'info', 'i']:
                    await self.show_stats()

                elif command in ['clear', 'c']:
                    self.mindmap_loaded = False
                    self.current_file = None
                    console.print("🧹 [yellow]Mindmap cleared. Load a new one to continue.[/yellow]")

                elif command in ['load-sample', 'sample', 'ls']:
                    console.print("📚 [blue]Loading sample mindmap...[/blue]")
                    try:
                        sample_mindmap = create_sample_mindmap()
                        await graph_builder.build_from_mindmap(sample_mindmap)
                        self.mindmap_loaded = True
                        self.current_file = "sample_mindmap"
                        console.print("✅ [green]Sample mindmap loaded![/green]")
                        console.print(f"📊 Contains {len(sample_mindmap.children)} main topics")
                    except Exception as e:
                        console.print(f"❌ [red]Error loading sample:[/red] {e}")

                else:
                    console.print(f"❌ [red]Unknown command: {command}[/red]")
                    console.print("💡 Type 'help' for available commands.")
                    console.print("   Available: load, ask, search, stats, clear, help, quit")

            except KeyboardInterrupt:
                console.print("\n👋 [yellow]Goodbye![/yellow]")
                break
            except Exception as e:
                console.print(f"❌ [red]Error:[/red] {e}")
                console.print("💡 Type 'help' for available commands.")

# Global CLI instance
cli = GraphRAG_CLI()

# Typer Commands
@app.command()
def load(
    file_path: str = typer.Argument(..., help="Path to mindmap file"),
    format_type: Optional[str] = typer.Option(None, help="Format: json, opml, md"),
    clear_first: bool = typer.Option(False, help="Clear graph before loading")
):
    """Load a mindmap file into the knowledge graph."""
    async def _load():
        try:
            if clear_first:
                await graph_builder.clear()
                console.print("🧹 [yellow]Cleared existing graph[/yellow]")

            success = await cli.load_mindmap(file_path, format_type)
            if success:
                typer.echo("✅ Mindmap loaded successfully")

        except Exception as e:
            console.print(f"❌ [red]Error loading mindmap:[/red] {e}")
            raise typer.Exit(1)

    asyncio.run(_load())

@app.command()
def load_sample():
    """Load a sample injury rehabilitation mindmap."""
    async def _load_sample():
        try:
            sample_mindmap = create_sample_mindmap()
            await graph_builder.build_from_mindmap(sample_mindmap)
            cli.mindmap_loaded = True
            cli.current_file = "sample_mindmap"
            console.print("✅ [green]Sample mindmap loaded![/green]")
            console.print(f"📊 Contains {len(sample_mindmap.children)} main topics")

        except Exception as e:
            console.print(f"❌ [red]Error loading sample:[/red] {e}")
            raise typer.Exit(1)

    asyncio.run(_load_sample())

@app.command()
def ask(
    question: str = typer.Argument(..., help="Question to ask"),
    show_context: bool = typer.Option(False, help="Show retrieved context"),
    show_sources: bool = typer.Option(True, help="Show source URLs")
):
    """Ask a question about the loaded mindmap."""
    asyncio.run(cli.ask_question(question, show_context, show_sources))

@app.command()
def search(
    query: str = typer.Argument(..., help="Search term"),
    limit: int = typer.Option(10, help="Maximum results to return")
):
    """Search for concepts in the knowledge graph."""
    asyncio.run(cli.search_concepts(query, limit))

@app.command()
def stats():
    """Show statistics about the knowledge graph."""
    asyncio.run(cli.show_stats())

@app.command()
def clear():
    """Clear all data from the knowledge graph."""
    async def _clear():
        try:
            await graph_builder.clear()
            cli.mindmap_loaded = False
            cli.current_file = None
            console.print("🧹 [yellow]Knowledge graph cleared[/yellow]")

        except Exception as e:
            console.print(f"❌ [red]Error clearing graph:[/red] {e}")
            raise typer.Exit(1)

    asyncio.run(_clear())

@app.command()
def interactive():
    """Start interactive mode with full CLI interface."""
    asyncio.run(cli.run_interactive())

@app.command()
def help():
    """Show comprehensive help information."""
    cli.show_help()

@app.callback(invoke_without_command=True)
def main_callback(ctx: typer.Context):
    """Main callback - show help if no command provided."""
    if ctx.invoked_subcommand is None:
        console.print("\n🎯 GraphRAG - Unified CLI")
        console.print("Query mindmap knowledge bases with AI assistance\n")

        console.print("📋 Quick Commands:")
        console.print("  graphrag load <file>     Load a mindmap")
        console.print("  graphrag ask <question>  Ask questions")
        console.print("  graphrag search <term>   Search concepts")
        console.print("  graphrag interactive     Start interactive mode")
        console.print("  graphrag --help          Show full help\n")

        console.print("💡 Tip: Use 'graphrag interactive' for the full experience!\n")

if __name__ == "__main__":
    app()
