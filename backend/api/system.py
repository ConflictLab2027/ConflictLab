
import json
from threading import Lock
from time import monotonic
import platform
import shutil
import subprocess
import urllib.request

import psutil

from fastapi import APIRouter
from backend.config import settings
from backend.database import get_connection

router = APIRouter(
    prefix="/api/system",
    tags=["System"],
)


def check_database():
    try:
        with get_connection() as connection:
            connection.execute("SELECT 1").fetchone()
        return "Operational"
    except Exception:
        return "Unavailable"


def check_ollama():
    try:
        url = settings.ollama_url.rstrip("/") + "/api/tags"

        with urllib.request.urlopen(url, timeout=2) as response:
            data = json.load(response)

        models = [
            model["name"]
            for model in data.get("models", [])
        ]

        return {
            "status": "Operational",
            "models": models,
            "configured_model": settings.model_name,
            "model_available": settings.model_name in models,
        }

    except Exception:
        return {
            "status": "Unavailable",
            "models": [],
            "configured_model": settings.model_name,
            "model_available": None,
        }


def check_gpu():

    executable = shutil.which("nvidia-smi")

    if not executable:
        return {
            "status": "Unavailable",
            "devices": [],
        }

    try:
        result = subprocess.run(
            [
                executable,
                "--query-gpu=name,memory.total,memory.used,utilization.gpu,temperature.gpu",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
            creationflags=getattr(
                subprocess, "CREATE_NO_WINDOW", 0
            ),
        )

        devices = []

        for line in result.stdout.strip().splitlines():

            name, total, used, utilization, temperature = [
                value.strip()
                for value in line.split(",")
            ]

            devices.append({
                "name": name,
                "memory_total_mb": float(total),
                "memory_used_mb": float(used),
                "utilization": float(utilization),
                "temperature": float(temperature),
            })

        return {
            "status": "Operational" if devices else "Unavailable",
            "devices": devices,
        }

    except Exception:
        return {
            "status": "Unavailable",
            "devices": [],
        }


_sampling = Lock()
_sample = None


@router.get("/health")
def system_health():
    """Share expensive hardware probes across overlapping dashboard polls."""
    global _sample
    key = (settings.ollama_url, settings.model_name, settings.base_dir)
    with _sampling:
        if _sample is None or key != _sample[0] or monotonic()-_sample[1] >= 2:
            _sample = (key, monotonic(), _sample_system())
        return {**_sample[2], "database": check_database()}


def _sample_system():

    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(str(settings.base_dir))

    return {
        "backend": "Operational",
        "version": settings.app_version,
        "environment": settings.environment,
        "os": platform.platform(),
        "python": platform.python_version(),

        "cpu": {
            "name": platform.processor(),
            "physical_cores": psutil.cpu_count(logical=False),
            "logical_cores": psutil.cpu_count(logical=True),
            "usage": psutil.cpu_percent(interval=0.2),
        },

        "memory": {
            "total_gb": round(memory.total / 1024**3, 2),
            "used_gb": round(memory.used / 1024**3, 2),
            "usage": memory.percent,
        },

        "disk": {
            "total_gb": round(disk.total / 1024**3, 2),
            "free_gb": round(disk.free / 1024**3, 2),
            "usage": disk.percent,
        },

        "gpu": check_gpu(),
        "ollama": check_ollama(),
    }
