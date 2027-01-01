
from fastapi import APIRouter
from backend.config import settings

router = APIRouter(
    prefix="/api/settings",
    tags=["Settings"],
)


@router.get("")
def get_settings():

    return {
        "application": {
            "name": settings.app_name,
            "version": settings.app_version,
            "environment": settings.environment,
            "debug": settings.debug,
        },
        "server": {
            "host": settings.host,
            "port": settings.port,
        },
        "model": {
            "provider": "Ollama",
            "url": settings.ollama_url,
            "name": settings.model_name,
            "temperature": settings.model_temperature,
            "timeout": settings.model_timeout,
            "context": settings.model_context,
            "max_output": settings.model_max_output,
            "retries": settings.model_retries,

        },
        "agents": {
            "maximum_agents": settings.max_agents,
            "maximum_resolution_attempts":
                settings.max_resolution_attempts,
            "test_timeout": settings.test_timeout,
        },
        "storage": {
            "database": str(settings.database_path),
            "workspaces": str(settings.workspaces_dir),
            "logs": str(settings.logs_dir),
        },
        "logging": {
            "level": settings.log_level,
        },
    }
