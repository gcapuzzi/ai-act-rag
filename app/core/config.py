"""
Configuration loader.
Reads config.yaml and .env, exposes a single `settings` singleton.
"""

import os
import yaml
from dotenv import load_dotenv

# Load .env variables into the process environment
load_dotenv()


class Settings:
    """Centralised application settings loaded from config.yaml and .env."""

    def __init__(self) -> None:
        config_path = os.path.join(os.path.dirname(__file__), "..", "..", "config.yaml")
        with open(os.path.normpath(config_path), "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)

        # App
        self.app_name: str = cfg["app"]["name"]
        self.app_version: str = cfg["app"]["version"]
        self.host: str = cfg["app"]["host"]
        self.port: int = cfg["app"]["port"]
        self.frontend_dir: str = cfg["app"]["frontend_dir"]

        # LLM
        self.llm_model: str = cfg["llm"]["model"]
        self.llm_temperature: float = cfg["llm"]["temperature"]
        self.llm_max_tokens: int = cfg["llm"]["max_tokens"]
        self.scoring_trigger_turns: int = cfg["llm"]["scoring_trigger_turns"]

        # Embeddings
        self.embedding_model: str = cfg["embeddings"]["model"]

        # Vector store
        self.chroma_persist_dir: str = cfg["vector_store"]["persist_directory"]
        self.chroma_collection: str = cfg["vector_store"]["collection_name"]
        self.top_k: int = cfg["vector_store"]["top_k"]

        # Ingestion
        self.knowledge_base_path: str = cfg["ingestion"]["knowledge_base_path"]
        self.chunk_size: int = cfg["ingestion"]["chunk_size"]
        self.chunk_overlap: int = cfg["ingestion"]["chunk_overlap"]

        # Scoring thresholds
        self.strong_fit_threshold: int = cfg["scoring"]["strong_fit_threshold"]
        self.possible_fit_threshold: int = cfg["scoring"]["possible_fit_threshold"]

        # OpenAI key (from .env)
        self.openai_api_key: str = os.environ.get("OPENAI_API_KEY", "")
        if not self.openai_api_key:
            raise EnvironmentError(
                "OPENAI_API_KEY is not set. Please add it to your .env file."
            )


# Module-level singleton – import this everywhere
settings = Settings()
