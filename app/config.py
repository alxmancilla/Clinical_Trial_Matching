"""
Configuration management using Pydantic Settings
"""
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # MongoDB
    mongodb_uri: str
    mongodb_db_name: str = "clinical_trial_matching"

    # Grove AI (OpenAI-compatible endpoint)
    grove_api_key: str
    grove_endpoint: str
    openai_model: str = "gpt-4o"

    # Voyage AI
    voyage_api_key: str
    voyage_endpoint: str = "https://ai.mongodb.com/v1/embeddings"
    voyage_model: str = "voyage-4-large"

    # Application
    log_level: str = "INFO"
    environment: str = "development"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Vector Search
    vector_index_name: str = "trial_criteria_vector_index"
    embedding_dimension: int = 1024  # Voyage AI dimension

    # Hybrid Search (Phase 0.2.1)
    enable_hybrid_search: bool = True  # Enable hybrid search (vector + full-text)
    hybrid_vector_weight: float = 0.7  # Weight for vector search score
    hybrid_text_weight: float = 0.3  # Weight for text search score

    # Agent Configuration
    agent_temperature: float = 0.0

    @field_validator('grove_endpoint')
    @classmethod
    def normalize_grove_endpoint(cls, v: str) -> str:
        """Strip /chat/completions suffix if the full URL was set instead of the base URL"""
        if v.endswith('/chat/completions'):
            return v[:-len('/chat/completions')]
        return v

    # Pydantic v2 configuration
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore"  # Ignore extra fields in .env for backward compatibility
    )


# Global settings instance
settings = Settings()

