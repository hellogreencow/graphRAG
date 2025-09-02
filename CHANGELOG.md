# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial release of GraphRAG system
- Multi-format mindmap parsing (JSON, OPML, Markdown)
- Dual backend support (NetworkX for development, Neo4j for production)
- Intelligent RAG with entity extraction and graph traversal
- Multiple LLM provider support (OpenAI, Anthropic, OpenRouter)
- Vector embeddings with Voyage AI integration
- Comprehensive CLI interface
- Rich progress indicators and interactive mode
- Robust error handling and validation
- Complete test suite with integration tests
- Professional documentation and examples

### Changed
- N/A (Initial release)

### Deprecated
- N/A

### Removed
- N/A

### Fixed
- N/A

### Security
- N/A

## [0.1.0] - 2024-01-XX

### Added
- Core GraphRAG architecture with modular components
- Mindmap parsing for various formats (JSON, OPML, Markdown)
- Graph database backends (NetworkX, Neo4j)
- RAG orchestration with entity extraction
- Multiple LLM provider integrations
- Vector search capabilities
- CLI interface with comprehensive commands
- Comprehensive test coverage
- Documentation and examples

### Technical Details
- **Python Version**: 3.8+
- **Dependencies**: Neo4j, NetworkX, OpenAI, Anthropic, VoyageAI
- **Architecture**: Modular design with clear separation of concerns
- **Testing**: pytest with comprehensive coverage
- **Documentation**: Sphinx-compatible docstrings

---

## Release Notes

### Version 0.1.0
This is the initial release of GraphRAG, a comprehensive system for converting mindmaps into knowledge graphs with intelligent querying capabilities.

**Key Features:**
- Parse mindmaps from JSON, OPML, and Markdown formats
- Build knowledge graphs using NetworkX or Neo4j
- Intelligent RAG with entity extraction and relationship discovery
- Support for multiple LLM providers
- Vector embeddings for semantic search
- Rich CLI interface with interactive mode
- Comprehensive testing and documentation

**Breaking Changes:**
- None (initial release)

**Known Issues:**
- Requires API keys for LLM providers (documented in setup)
- Neo4j backend requires separate database setup
- Large mindmaps may require significant memory

**Migration Guide:**
- None required (initial release)

---

## Contributing to Changelog

When making changes:

1. **Added** - for new features
2. **Changed** - for changes in existing functionality
3. **Deprecated** - for soon-to-be removed features
4. **Removed** - for now removed features
5. **Fixed** - for any bug fixes
6. **Security** - in case of vulnerabilities

Use present tense for changes: "Add feature" not "Added feature"
Reference issue numbers when applicable: `Fix parsing issue (#123)`

---

## Future Releases

### Planned for v0.2.0
- [ ] Enhanced relationship discovery algorithms
- [ ] Additional mindmap format support
- [ ] Improved vector search optimization
- [ ] Web interface for graph visualization
- [ ] Plugin system for custom parsers

### Planned for v0.3.0
- [ ] Multi-modal content support (images, PDFs)
- [ ] Advanced graph analytics
- [ ] Real-time collaboration features
- [ ] Integration with external knowledge sources
- [ ] Performance optimizations for large graphs
