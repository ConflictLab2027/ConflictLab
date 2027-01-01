
"""Conflict Lab environment diagnostic system."""

import sys
import platform
import shutil
import sqlite3
import subprocess
import importlib
from pathlib import Path

import psutil


# Locate project root
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

results = {"PASS": 0, "WARNING": 0, "FAIL": 0}


def report(status, message):
    """Display and record a diagnostic result."""
    results[status] += 1
    print(f"[{status}] {message}")


def section(title):
    """Display section heading."""
    print("\n" + "-" * 55)
    print(title)
    print("-" * 55)


def main():
    print("=" * 55)
    print("CONFLICT LAB - ENVIRONMENT HEALTH CHECK")
    print("=" * 55)

    # 1. System information
    section("1. SYSTEM INFORMATION")

    ram = psutil.virtual_memory().total / (1024 ** 3)
    disk = shutil.disk_usage(ROOT).free / (1024 ** 3)

    print(f"Operating system: {platform.system()}")
    print(f"OS version: {platform.version()}")
    print(f"Architecture: {platform.machine()}")
    print(f"Processor: {platform.processor()}")
    print(f"Physical CPU cores: {psutil.cpu_count(logical=False)}")
    print(f"Logical CPU cores: {psutil.cpu_count(logical=True)}")
    print(f"Total RAM: {ram:.2f} GB")
    print(f"Available storage: {disk:.2f} GB")

    if ram >= 7.5:
        report("PASS", "RAM meets initial development target")
    else:
        report("WARNING", "Limited RAM for local AI models")

    if disk >= 10:
        report("PASS", "Sufficient initial storage")
    else:
        report("WARNING", "Available storage below 10 GB")

    # 2. Python environment
    section("2. PYTHON ENVIRONMENT")

    print(f"Python version: {platform.python_version()}")
    print(f"Interpreter: {sys.executable}")

    if sys.version_info[:2] == (3, 12):
        report("PASS", "Python 3.12 detected")
    else:
        report("FAIL", "Expected Python 3.12")

    if Path(sys.prefix).name.lower() == "conflictlab":
        report("PASS", "Conflict Lab environment detected")
    else:
        report("FAIL", "Incorrect Python environment")

    # 3. Git
    section("3. GIT AVAILABILITY")

    try:
        git = subprocess.check_output(
            ["git", "--version"],
            text=True,
        ).strip()
        report("PASS", git)
    except Exception as error:
        report("FAIL", f"Git unavailable: {error}")

    # 4. Dependencies
    section("4. PROJECT DEPENDENCIES")

    dependencies = [
        "fastapi",
        "uvicorn",
        "pandas",
        "numpy",
        "plotly",
        "pytest",
        "psutil",
        "pydantic_settings",
        "httpx",
    ]

    for package in dependencies:
        try:
            importlib.import_module(package)
            report("PASS", f"{package} imported successfully")
        except Exception as error:
            report("FAIL", f"{package}: {error}")

    # 5. Project structure
    section("5. PROJECT STRUCTURE")

    directories = [
        "backend",
        "frontend",
        "research",
        "tests",
        "workspaces",
        "docs",
        "scripts",
        "data",
        "logs",
        "workspaces/original",
        "workspaces/agent_a",
        "workspaces/agent_b",
        "workspaces/resolution",
    ]

    for directory in directories:
        if (ROOT / directory).is_dir():
            report("PASS", f"Directory: {directory}")
        else:
            report("FAIL", f"Missing directory: {directory}")

    files = [
        "requirements.txt",
        "environment.yml",
        ".env.example",
        "backend/config.py",
        "backend/logger.py",
        "backend/main.py",
        "scripts/Setup_Windows.bat",
        "scripts/Start_Windows.bat",
    ]

    for filename in files:
        if (ROOT / filename).is_file():
            report("PASS", f"File: {filename}")
        else:
            report("FAIL", f"Missing file: {filename}")

    # 6. SQLite
    section("6. SQLITE DATABASE ENGINE")

    try:
        with sqlite3.connect(":memory:") as connection:
            value = connection.execute("SELECT 1").fetchone()

        assert value == (1,)
        report("PASS", f"SQLite {sqlite3.sqlite_version}")
    except Exception as error:
        report("FAIL", f"SQLite error: {error}")

    # 7. Configuration and logging
    section("7. CONFIGURATION AND LOGGING")

    try:
        from backend.config import settings

        report("PASS", "Application configuration loaded")
        print(f"Application: {settings.app_name}")
        print(f"Version: {settings.app_version}")
        print(f"Configured model: {settings.model_name}")
    except Exception as error:
        report("FAIL", f"Configuration error: {error}")

    try:
        from backend.logger import logger

        logger.info("Environment health check executed")
        report("PASS", "Application logger initialized")
    except Exception as error:
        report("FAIL", f"Logging error: {error}")

    # 8. API functionality
    section("8. BACKEND API")

    try:
        from fastapi.testclient import TestClient
        from backend.main import app

        with TestClient(app) as client:
            response = client.get("/")
            assert response.status_code == 200
            assert response.json()["status"] == "running"
            report("PASS", "Home endpoint operational")

            response = client.get("/health")
            assert response.status_code == 200
            assert response.json()["status"] == "healthy"
            report("PASS", "Health endpoint operational")

    except Exception as error:
        report("FAIL", f"API verification error: {error}")

    # 9. Local AI readiness
    section("9. LOCAL AI READINESS")

    if shutil.which("ollama"):
        report("PASS", "Ollama executable detected")
    else:
        report("WARNING", "Ollama not detected in PATH")

    report(
        "WARNING",
        "AI model availability and performance not yet tested",
    )

    # Final summary
    section("FINAL DIAGNOSTIC REPORT")

    print(f"Passed:   {results['PASS']}")
    print(f"Warnings: {results['WARNING']}")
    print(f"Failed:   {results['FAIL']}")
    print(f"Total:    {sum(results.values())}")

    if results["FAIL"] == 0:
        print("\nSTATUS: DEVELOPMENT ENVIRONMENT READY")
        return 0

    print("\nSTATUS: ENVIRONMENT REQUIRES ATTENTION")
    return 1


if __name__ == "__main__":
    sys.exit(main())
