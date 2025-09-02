"""Configuration management for GraphRAG system."""
import os
from typing import Optional

try:
    from pydantic import BaseSettings, Field
except ImportError:
    # Pydantic v2 compatibility
    from pydantic_settings import BaseSettings
    from pydantic import Field

try:
    from pydantic import ConfigDict
except ImportError:
    ConfigDict = None


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database Configuration
    neo4j_uri: str = Field(default="bolt://localhost:7687", env="NEO4J_URI")
    neo4j_user: str = Field(default="neo4j", env="NEO4J_USER")
    neo4j_password: str = Field(default="password", env="NEO4J_PASSWORD")

    # LLM Configuration
    openrouter_api_key: Optional[str] = Field(default=None, env="OPENROUTER_API_KEY")
    openrouter_model: str = Field(default="anthropic/claude-3.5-sonnet", env="OPENROUTER_MODEL")

    # Embedding Configuration
    voyage_api_key: Optional[str] = Field(default=None, env="VOYAGE_API_KEY")
    voyage_model: str = Field(default="voyage-large-2-instruct", env="VOYAGE_MODEL")

    # Application Settings
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    max_context_nodes: int = Field(default=150, env="MAX_CONTEXT_NODES")
    max_evidence_nodes: int = Field(default=50, env="MAX_EVIDENCE_NODES")
    graph_depth: int = Field(default=2, env="GRAPH_DEPTH")

    # Use local NetworkX if Neo4j not available
    use_local_graph: bool = Field(default=True, env="USE_LOCAL_GRAPH")

    # Advanced debugging options
    debug_performance: bool = Field(default=False, env="DEBUG_PERFORMANCE")
    debug_queries: bool = Field(default=False, env="DEBUG_QUERIES")
    debug_graph_operations: bool = Field(default=False, env="DEBUG_GRAPH_OPERATIONS")
    request_timeout: int = Field(default=30, env="REQUEST_TIMEOUT")
    max_retries: int = Field(default=3, env="MAX_RETRIES")

    # Production optimization
    enable_response_cache: bool = Field(default=True, env="ENABLE_RESPONSE_CACHE")
    enable_graph_cache: bool = Field(default=True, env="ENABLE_GRAPH_CACHE")
    batch_size: int = Field(default=100, env="BATCH_SIZE")
    memory_limit_mb: int = Field(default=1024, env="MEMORY_LIMIT_MB")

    if ConfigDict:
        # Pydantic v2 configuration
        model_config = ConfigDict(
            env_file=".env",
            case_sensitive=False,
        )
    else:
        # Fallback for older versions
        class Config:
            env_file = ".env"
            case_sensitive = False


# Global settings instance
settings = Settings()
