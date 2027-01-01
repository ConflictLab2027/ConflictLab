
"""Project management API for Conflict Lab."""

import sqlite3
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from backend.database import get_connection


router = APIRouter(
    prefix="/api/projects",
    tags=["Projects"],
)


# ==========================================
# Request models
# ==========================================

class ProjectCreate(BaseModel):

    name: str = Field(min_length=1, max_length=100)

    description: str = Field(
        default="",
        max_length=1000,
    )

    language: Literal["Python"] = "Python"

    agents: Literal[2] = 2

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:

        value = value.strip()

        if not value:
            raise ValueError("Project name cannot be empty.")

        return value


class ProjectUpdate(BaseModel):

    name: str = Field(min_length=1, max_length=100)

    description: str = Field(
        default="",
        max_length=1000,
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:

        value = value.strip()

        if not value:
            raise ValueError("Project name cannot be empty.")

        return value


# ==========================================
# List projects
# ==========================================

@router.get("")
def list_projects():

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT *
            FROM projects
            ORDER BY updated_at DESC, id DESC
        """).fetchall()

        return [dict(row) for row in rows]


# ==========================================
# Create project
# ==========================================

@router.post("", status_code=201)
def create_project(project: ProjectCreate):

    try:

        with get_connection() as connection:

            cursor = connection.execute("""
                INSERT INTO projects (
                    name,
                    description,
                    language,
                    agents
                )
                VALUES (?, ?, ?, ?)
            """, (
                project.name,
                project.description,
                project.language,
                project.agents,
            ))

            project_id = cursor.lastrowid

            connection.execute("""
                INSERT INTO activity_logs (
                    project_id,
                    action,
                    message
                )
                VALUES (?, ?, ?)
            """, (
                project_id,
                "PROJECT_CREATED",
                f"Project created: {project.name}",
            ))

            row = connection.execute("""
                SELECT *
                FROM projects
                WHERE id = ?
            """, (project_id,)).fetchone()

            return dict(row)

    except sqlite3.IntegrityError as error:

        raise HTTPException(
            status_code=409,
            detail="A project with this name already exists.",
        ) from error


# ==========================================
# Retrieve individual project
# ==========================================

@router.get("/{project_id}")
def get_project(project_id: int):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT *
            FROM projects
            WHERE id = ?
        """, (project_id,)).fetchone()

        if row is None:

            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

        return dict(row)


# ==========================================
# Update project
# ==========================================

@router.put("/{project_id}")
def update_project(
    project_id: int,
    project: ProjectUpdate,
):

    try:

        with get_connection() as connection:

            cursor = connection.execute("""
                UPDATE projects
                SET name = ?,
                    description = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                project.name,
                project.description,
                project_id,
            ))

            if cursor.rowcount == 0:

                raise HTTPException(
                    status_code=404,
                    detail="Project not found.",
                )

            connection.execute("""
                INSERT INTO activity_logs (
                    project_id,
                    action,
                    message
                )
                VALUES (?, ?, ?)
            """, (
                project_id,
                "PROJECT_UPDATED",
                f"Project updated: {project.name}",
            ))

            row = connection.execute("""
                SELECT *
                FROM projects
                WHERE id = ?
            """, (project_id,)).fetchone()

            return dict(row)

    except sqlite3.IntegrityError as error:

        raise HTTPException(
            status_code=409,
            detail="A project with this name already exists.",
        ) from error


# ==========================================
# Delete project
# ==========================================

@router.delete("/{project_id}")
def delete_project(project_id: int):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT name
            FROM projects
            WHERE id = ?
        """, (project_id,)).fetchone()

        if row is None:

            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

        experiment_count = connection.execute("""
            SELECT COUNT(*)
            FROM experiments
            WHERE project_id = ?
        """, (project_id,)).fetchone()[0]

        if experiment_count > 0:

            raise HTTPException(
                status_code=409,
                detail="Cannot delete a project containing experiments.",
            )

        project_name = row["name"]

        if connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='repositories'"
        ).fetchone():
            if connection.execute(
                "SELECT 1 FROM repositories WHERE project_id = ?",
                (project_id,)
            ).fetchone():
                raise HTTPException(
                    status_code=409,
                    detail="Projects with imported repositories cannot be deleted."
                )
        connection.execute("""
            DELETE FROM projects
            WHERE id = ?
        """, (project_id,))

        connection.execute("""
            INSERT INTO activity_logs (
                action,
                message
            )
            VALUES (?, ?)
        """, (
            "PROJECT_DELETED",
            f"Project deleted: {project_name}",
        ))

        return {
            "message": "Project deleted successfully.",
            "project_id": project_id,
        }
