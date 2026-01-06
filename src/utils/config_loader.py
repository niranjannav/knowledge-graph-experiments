"""
Configuration loader utility.

Loads configuration from environment variables and YAML files.
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv
from pydantic import BaseModel, Field


class CompanyConfig(BaseModel):
    """Company configuration."""
    name: str
    ticker: str
    cik: str


class Config(BaseModel):
    """Application configuration."""
    # API Keys
    anthropic_api_key: str = Field(..., alias="ANTHROPIC_API_KEY")
    openai_api_key: str = Field(..., alias="OPENAI_API_KEY")

    # Neo4j Configuration
    neo4j_uri: str = Field(..., alias="NEO4J_URI")
    neo4j_user: str = Field(..., alias="NEO4J_USER")
    neo4j_password: str = Field(..., alias="NEO4J_PASSWORD")

    # PostgreSQL Configuration
    postgres_host: str = Field(..., alias="POSTGRES_HOST")
    postgres_port: int = Field(default=5432, alias="POSTGRES_PORT")
    postgres_db: str = Field(..., alias="POSTGRES_DB")
    postgres_user: str = Field(..., alias="POSTGRES_USER")
    postgres_password: str = Field(..., alias="POSTGRES_PASSWORD")

    # Experiment Configuration
    max_context_tokens: int = Field(default=8000, alias="MAX_CONTEXT_TOKENS")
    llm_model: str = Field(..., alias="LLM_MODEL")
    embedding_model: str = Field(..., alias="EMBEDDING_MODEL")
    embedding_dimensions: int = Field(default=1536, alias="EMBEDDING_DIMENSIONS")

    # Company Configuration
    companies: List[CompanyConfig] = Field(default_factory=list)
    fiscal_years: List[int] = Field(default_factory=list)
    filing_types: List[str] = Field(default_factory=list)

    class Config:
        populate_by_name = True


def load_config(env_file: Optional[str] = None, companies_yaml: Optional[str] = None) -> Config:
    """
    Load configuration from environment and YAML files.

    Args:
        env_file: Path to .env file (default: .env in project root)
        companies_yaml: Path to companies.yaml (default: config/companies.yaml)

    Returns:
        Config object with all settings
    """
    # Determine project root
    project_root = Path(__file__).parent.parent.parent

    # Load environment variables
    if env_file is None:
        env_file = project_root / ".env"

    if Path(env_file).exists():
        load_dotenv(env_file)
    else:
        print(f"Warning: Environment file {env_file} not found. Using environment variables only.")

    # Load companies configuration
    if companies_yaml is None:
        companies_yaml = project_root / "config" / "companies.yaml"

    companies_config = {}
    if Path(companies_yaml).exists():
        with open(companies_yaml, 'r') as f:
            companies_config = yaml.safe_load(f)
    else:
        print(f"Warning: Companies config {companies_yaml} not found.")

    # Build configuration dict
    config_dict = {
        "ANTHROPIC_API_KEY": os.getenv("ANTHROPIC_API_KEY", ""),
        "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY", ""),
        "NEO4J_URI": os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        "NEO4J_USER": os.getenv("NEO4J_USER", "neo4j"),
        "NEO4J_PASSWORD": os.getenv("NEO4J_PASSWORD", "password123"),
        "POSTGRES_HOST": os.getenv("POSTGRES_HOST", "localhost"),
        "POSTGRES_PORT": int(os.getenv("POSTGRES_PORT", "5432")),
        "POSTGRES_DB": os.getenv("POSTGRES_DB", "kg_experiments"),
        "POSTGRES_USER": os.getenv("POSTGRES_USER", "kguser"),
        "POSTGRES_PASSWORD": os.getenv("POSTGRES_PASSWORD", "password123"),
        "MAX_CONTEXT_TOKENS": int(os.getenv("MAX_CONTEXT_TOKENS", "8000")),
        "LLM_MODEL": os.getenv("LLM_MODEL", "claude-sonnet-4.5-20250929"),
        "EMBEDDING_MODEL": os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"),
        "EMBEDDING_DIMENSIONS": int(os.getenv("EMBEDDING_DIMENSIONS", "1536")),
        "companies": [CompanyConfig(**c) for c in companies_config.get("companies", [])],
        "fiscal_years": companies_config.get("fiscal_years", []),
        "filing_types": companies_config.get("filing_types", []),
    }

    return Config(**config_dict)


def get_project_root() -> Path:
    """Get the project root directory."""
    return Path(__file__).parent.parent.parent


def get_data_dir() -> Path:
    """Get the data directory."""
    return get_project_root() / "data"


def get_canonical_data_dir() -> Path:
    """Get the canonical data directory."""
    path = get_data_dir() / "canonical"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_raw_data_dir() -> Path:
    """Get the raw data directory."""
    path = get_data_dir() / "raw"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_postgres_connection_string(config: Config) -> str:
    """
    Get PostgreSQL connection string.

    Args:
        config: Configuration object

    Returns:
        SQLAlchemy connection string
    """
    return (
        f"postgresql://{config.postgres_user}:{config.postgres_password}"
        f"@{config.postgres_host}:{config.postgres_port}/{config.postgres_db}"
    )
