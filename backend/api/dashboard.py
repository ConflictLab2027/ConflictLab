
"""Dashboard statistics API for Conflict Lab."""

from fastapi import APIRouter

from backend.database import get_connection


router = APIRouter(
    prefix="/api/dashboard",
    tags=["Dashboard"],
)


@router.get("")
def get_dashboard():

    with get_connection() as connection:

        total_projects = connection.execute(
            "SELECT COUNT(*) FROM projects"
        ).fetchone()[0]

        total_experiments = connection.execute(
            "SELECT COUNT(*) FROM experiments"
        ).fetchone()[0]

        recent_projects = connection.execute("""
            SELECT *
            FROM projects
            ORDER BY updated_at DESC, id DESC
            LIMIT 5
        """).fetchall()

        recent_activity = connection.execute("""
            SELECT *
            FROM activity_logs
            ORDER BY id DESC
            LIMIT 10
        """).fetchall()

        return {
            "total_projects": total_projects,
            "total_experiments": total_experiments,
            "detected_conflicts": None,
            "resolved_conflicts": None,
            "database_status": "operational",
            "recent_projects": [
                dict(row) for row in recent_projects
            ],
            "recent_activity": [
                dict(row) for row in recent_activity
            ],
        }
