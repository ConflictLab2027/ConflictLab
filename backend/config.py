
"""Central configuration for Conflict Lab."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application-wide configuration."""

    # Application
    app_name: str = "Conflict Lab"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = True

    # Backend server
    host: str = "127.0.0.1"
    port: int = 8000

    # Project directories
    base_dir: Path = BASE_DIR
    backend_dir: Path = BASE_DIR / "backend"
    frontend_dir: Path = BASE_DIR / "frontend"
    research_dir: Path = BASE_DIR / "research"
    workspaces_dir: Path = BASE_DIR / "workspaces"
    logs_dir: Path = BASE_DIR / "logs"
    data_dir: Path = BASE_DIR / "data"

    # Database
    database_path: Path = BASE_DIR / "data" / "conflictlab.db"

    # AI model configuration
    ollama_url: str = "http://localhost:11434"
    model_name: str = "qwen2.5-coder:3b"
    model_temperature: float = 0.2
    model_timeout: int = 300
    model_context: int = 4096
    model_max_output: int = 1024
    model_retries: int = 2

    # Agent configuration
    max_agents: int = 2
    concurrent_agents: bool = False
    max_resolution_attempts: int = 3

    # Testing configuration
    test_timeout: int = 120

    # Logging configuration
    log_level: str = "INFO"
    log_file: Path = BASE_DIR / "logs" / "conflictlab.log"

    # Environment variable configuration
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_prefix="CONFLICTLAB_",
        extra="ignore",
    )


settings = Settings()
