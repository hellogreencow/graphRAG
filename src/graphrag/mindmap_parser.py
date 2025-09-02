"""Parser for various mindmap formats (JSON, OPML, Markdown)."""
import json
import re
from typing import Dict, List, Optional, Any, Union
from pathlib import Path
from datetime import datetime
import xml.etree.ElementTree as ET

from models import MindmapNode


class MindmapParser:
    """Parser for different mindmap formats."""

    @staticmethod
    def parse_file(file_path: Union[str, Path], format_type: Optional[str] = None) -> MindmapNode:
        """Parse mindmap from file based on format."""
        path = Path(file_path)

        if format_type is None:
            format_type = path.suffix.lower()

        # Normalize format_type
        format_type = format_type.lower().strip('.')
        if format_type in ['json']:
            return MindmapParser._parse_json(path)
        elif format_type in ['opml']:
            return MindmapParser._parse_opml(path)
        elif format_type in ['md', 'markdown']:
            return MindmapParser._parse_markdown(path)
        else:
            raise ValueError(f"Unsupported format: {format_type}")

    @staticmethod
    def _parse_json(file_path: Path) -> MindmapNode:
        """Parse JSON mindmap format."""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        return MindmapParser._json_to_node(data)

    @staticmethod
    def _json_to_node(data: Dict[str, Any]) -> MindmapNode:
        """Convert JSON data to MindmapNode."""
        # Handle different JSON structures
        if isinstance(data, dict):
            # Standard structure
            node_id = data.get('id') or data.get('title', 'root')
            title = data.get('title') or data.get('text', 'Root')

            # Extract children
            children_data = data.get('children', []) or data.get('nodes', [])
            children = [MindmapParser._json_to_node(child) for child in children_data]

            return MindmapNode(
                id=node_id,
                title=title,
                text=data.get('text'),
                summary=data.get('summary') or data.get('notes'),
                notes=data.get('notes'),
                tags=data.get('tags', []),
                links=data.get('links', []) or data.get('urls', []),
                source_url=data.get('source_url'),
                created_at=data.get('created_at'),
                children=children
            )
        else:
            raise ValueError("Invalid JSON structure for mindmap")

    @staticmethod
    def _parse_opml(file_path: Path) -> MindmapNode:
        """Parse OPML (Outline Processor Markup Language) format."""
        tree = ET.parse(file_path)
        root = tree.getroot()

        # Find the main outline
        body = root.find('body')
        if body is None:
            raise ValueError("Invalid OPML: no body element")

        outline = body.find('outline')
        if outline is None:
            raise ValueError("Invalid OPML: no outline in body")

        return MindmapParser._opml_to_node(outline)

    @staticmethod
    def _opml_to_node(element: ET.Element) -> MindmapNode:
        """Convert OPML element to MindmapNode."""
        title = element.get('text', element.get('title', 'Untitled'))
        node_id = element.get('id') or title

        # Extract notes and other attributes
        notes = element.get('notes', element.get('_note'))
        created = element.get('created')
        created_at = datetime.fromisoformat(created) if created else None

        # Extract links from various attributes
        links = []
        for attr in ['url', 'link', 'href']:
            if element.get(attr):
                links.append(element.get(attr))

        # Process children
        children = []
        for child in element:
            if child.tag == 'outline':
                children.append(MindmapParser._opml_to_node(child))

        return MindmapNode(
            id=node_id,
            title=title,
            notes=notes,
            created_at=created_at,
            links=links,
            children=children
        )

    @staticmethod
    def _parse_markdown(file_path: Path) -> MindmapNode:
        """Parse Markdown outline format."""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        return MindmapParser._markdown_to_node(content)

    @staticmethod
    def _markdown_to_node(content: str) -> MindmapNode:
        """Convert Markdown content to MindmapNode."""
        lines = content.split('\n')
        root = MindmapNode(id="root", title="Root", children=[])

        stack = [(0, root)]  # (level, node)

        for line in lines:
            if not line.strip():
                continue

            # Handle Plaud AI specific format:
            # 1. Main title: # Title
            # 2. Section headers: ## Title
            # 3. Blockquoted bullets: >- Text
            # 4. Indented bullets: >  - Text

            # Check for headings first
            heading_match = re.match(r'^(#{1,6})\s+(.+)$', line)
            if heading_match:
                hashes, title = heading_match.groups()
                level = len(hashes) - 1  # # = level 0, ## = level 1, etc.
                text = title.strip()
            else:
                # Check for blockquoted bullets: >- Text or >  - Text
                bullet_match = re.match(r'^(>+\s*)-(.+)$', line)
                if bullet_match:
                    quotes, text = bullet_match.groups()
                    level = len(quotes)  # Each > increases level
                    text = text.strip()
                else:
                    continue

            # Extract links from text
            links = re.findall(r'\[([^\]]+)\]\(([^)]+)\)', text)
            clean_text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1', text)

            # Create node
            node = MindmapNode(
                id=f"node_{len(root.children)}",
                title=clean_text.strip(),
                links=[url for _, url in links]
            )

            # Find parent at correct level (don't pop root level 0)
            while stack and stack[-1][0] >= level and level > 0:
                stack.pop()

            if stack:
                stack[-1][1].children.append(node)

            stack.append((level, node))

        return root


def create_sample_mindmap() -> MindmapNode:
    """Create a sample mindmap for testing."""
    return MindmapNode(
        id="injury_rehab",
        title="Injury Rehab",
        summary="Comprehensive injury rehabilitation strategies",
        children=[
            MindmapNode(
                id="load_management",
                title="Load Management",
                summary="Managing training load to prevent and recover from injuries",
                children=[
                    MindmapNode(
                        id="acute_chronic",
                        title="Acute:Chronic Ratio",
                        summary="Ratio of acute to chronic training load",
                        links=["https://example.com/acr"]
                    ),
                    MindmapNode(
                        id="periodization",
                        title="Periodization",
                        summary="Structured training cycles"
                    )
                ]
            ),
            MindmapNode(
                id="recovery",
                title="Sleep & Recovery",
                summary="Recovery strategies and sleep optimization",
                tags=["recovery", "sleep"],
                children=[
                    MindmapNode(
                        id="sleep_hygiene",
                        title="Sleep Hygiene",
                        summary="Best practices for sleep"
                    )
                ]
            )
        ]
    )
