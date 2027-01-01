from backend.api.commits import router as commits_router
from backend.api.workspaces import router as workspaces_router
from backend.api.repositories import router as repositories_router

"""Conflict Lab application entry point."""

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import settings
from backend.logger import logger
from backend.database import initialize_database
from backend.storage_lock import checked, exclusive
from backend.database import get_connection
from backend.services.workspace_database import initialize_workspace_database
from backend.api.projects import router as projects_router
from backend.api.dashboard import router as dashboard_router
from backend.api.activity import router as activity_router
from backend.api.system import router as system_router
from backend.api.experiments import router as experiments_router
from backend.api.settings import router as settings_router



# M05: Agent worker application lifecycle

from contextlib import asynccontextmanager
from starlette.concurrency import run_in_threadpool

from backend.agents.result_database import (
    initialize_result_database,
)

from backend.agents.task_lifecycle import (
    recover_interrupted_tasks,
)

from backend.agents.task_worker import AgentTaskWorker


from backend.agents.application_database import (
    initialize_application_database,
)


@asynccontextmanager
async def agent_lifespan(app):
    # Only the owner can recover interrupted tasks or initialize storage.
    with exclusive(settings.database_path):
        initialize_database()
        initialize_workspace_database()
        initialize_task_database()
        root = checked(settings.workspaces_dir)
        root.mkdir(parents=True, exist_ok=True)
        # Recovery scans both roots even when only the first agent has been provisioned.
        with get_connection() as db:
            for name in ("agent_a", "agent_b"):
                parent = checked(root/name)
                if not parent.exists() and not db.execute(
                    "SELECT 1 FROM agent_workspaces WHERE agent_name=? LIMIT 1", (name,)
                ).fetchone():
                    parent.mkdir()
        async with worker_lifespan(app):
            yield


@asynccontextmanager
async def worker_lifespan(app):

    initialize_result_database()
    initialize_application_database()

    recovered = recover_interrupted_tasks()

    logger.info(
        "Recovered interrupted agent tasks: %s",
        recovered,
    )

    worker = AgentTaskWorker()

    app.state.agent_worker = worker

    logger.info("Agent background worker started")

    try:
        yield

    finally:

        await run_in_threadpool(
            worker.shutdown,
            wait=True,
        )

        app.state.agent_worker = None

        logger.info("Agent background worker stopped")


app = FastAPI(
    lifespan=agent_lifespan,
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
    description=(
        "AST-Based Conflict Detection and "
        "SLM-Assisted Resolution in "
        "Multi-Agent Software Development"
    ),
)




app.include_router(projects_router)
app.include_router(dashboard_router)
app.include_router(activity_router)
app.include_router(system_router)
app.include_router(experiments_router)
app.include_router(settings_router)

# Frontend directory

FRONTEND_DIR = settings.frontend_dir


# Static frontend resources

app.mount(
    "/styles",
    StaticFiles(directory=FRONTEND_DIR / "styles"),
    name="styles",
)

app.mount(
    "/scripts",
    StaticFiles(directory=FRONTEND_DIR / "scripts"),
    name="scripts",
)

app.mount(
    "/assets",
    StaticFiles(directory=FRONTEND_DIR / "assets"),
    name="assets",
)


# Application interface

@app.get("/", include_in_schema=False)
def home():
    """Serve the Conflict Lab graphical interface."""

    return FileResponse(FRONTEND_DIR / "index.html")


# Application information API

@app.get("/api/info")
def application_info():
    """Return basic application information."""

    return {
        "application": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "message": "Welcome to Conflict Lab!",
    }


# Health check API

@app.get("/health")
def health_check():
    """Basic application health endpoint."""

    return {
        "status": "healthy",
        "environment": settings.environment,
        "version": settings.app_version,
    }


logger.info("Conflict Lab application initialized")


app.include_router(repositories_router)

app.include_router(workspaces_router)


from backend.api.file_explorer import router as file_explorer_router

app.include_router(file_explorer_router)

from backend.api.changes import router as changes_router

app.include_router(changes_router)

app.include_router(commits_router)


from backend.api.slm import router as slm_router
app.include_router(slm_router)


# M05: Independent coding agents

from backend.agents.task_database import initialize_task_database
from backend.api.agents import router as agents_router
from backend.api.ast_analysis import router as ast_router
from backend.api.conflicts import router as conflicts_router
from backend.api.reasoning import router as reasoning_router
from backend.api.resolution import router as resolution_router
from backend.api.validation import router as validation_router
from backend.api.merge import router as merge_router


app.include_router(agents_router)
app.include_router(ast_router)
app.include_router(conflicts_router)
app.include_router(reasoning_router)
app.include_router(resolution_router)
app.include_router(validation_router)
app.include_router(merge_router)

from backend.api.benchmark import router as benchmark_router
app.include_router(benchmark_router)

from backend.api.analytics import router as analytics_router
app.include_router(analytics_router)

from backend.api.reports import router as reports_router
app.include_router(reports_router)
