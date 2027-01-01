
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from backend.database import get_connection

router = APIRouter(
    prefix="/api/experiments",
    tags=["Experiments"],
)


class ExperimentCreate(BaseModel):

    project_id: int
    name: str = Field(min_length=1, max_length=150)


@router.get("")
def list_experiments(project_id: int | None = None):

    with get_connection() as connection:

        query = '''
            SELECT experiments.*, projects.name AS project_name
            FROM experiments
            JOIN projects
            ON projects.id = experiments.project_id
        '''

        parameters = ()

        if project_id is not None:

            query += " WHERE experiments.project_id = ?"
            parameters = (project_id,)

        query += " ORDER BY experiments.id DESC"

        rows = connection.execute(
            query, parameters
        ).fetchall()

        return [dict(row) for row in rows]


@router.post("", status_code=201)
def create_experiment(payload: ExperimentCreate):

    name = payload.name.strip()

    if not name:
        raise HTTPException(
            status_code=422,
            detail="Experiment name cannot be empty."
        )

    with get_connection() as connection:

        project = connection.execute(
            "SELECT id FROM projects WHERE id = ?",
            (payload.project_id,)
        ).fetchone()

        if project is None:
            raise HTTPException(
                status_code=404,
                detail="Project not found."
            )

        cursor = connection.execute(
            '''
            INSERT INTO experiments
                (project_id, name, status)
            VALUES (?, ?, 'pending')
            ''',
            (payload.project_id, name)
        )

        experiment_id = cursor.lastrowid

        connection.execute(
            '''
            INSERT INTO activity_logs
                (project_id, action, message, level)
            VALUES (?, ?, ?, ?)
            ''',
            (
                payload.project_id,
                "EXPERIMENT_CREATED",
                "Experiment created: " + name,
                "INFO"
            )
        )

        row = connection.execute(
            "SELECT * FROM experiments WHERE id = ?",
            (experiment_id,)
        ).fetchone()

        return dict(row)


@router.get("/{experiment_id}")
def get_experiment(experiment_id: int):

    with get_connection() as connection:

        row = connection.execute(
            "SELECT * FROM experiments WHERE id = ?",
            (experiment_id,)
        ).fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Experiment not found."
            )

        return dict(row)


@router.delete("/{experiment_id}")
def delete_experiment(experiment_id: int):

    with get_connection() as connection:

        row = connection.execute(
            "SELECT * FROM experiments WHERE id = ?",
            (experiment_id,)
        ).fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Experiment not found."
            )

        if row["status"] != "pending":
            raise HTTPException(
                status_code=409,
                detail="Only pending experiments can be deleted."
            )

        connection.execute(
            "DELETE FROM experiments WHERE id = ?",
            (experiment_id,)
        )

        connection.execute(
            '''
            INSERT INTO activity_logs
                (project_id, action, message, level)
            VALUES (?, ?, ?, ?)
            ''',
            (
                row["project_id"],
                "EXPERIMENT_DELETED",
                "Experiment deleted: " + row["name"],
                "INFO"
            )
        )

        return {"deleted": True}
