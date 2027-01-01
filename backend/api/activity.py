
from fastapi import APIRouter, Query

from backend.database import get_connection

router = APIRouter(
    prefix="/api/activity",
    tags=["Activity"],
)


@router.get("")
def get_activity(
    limit: int = Query(default=100, ge=1, le=500)
):
    with get_connection() as connection:

        rows = connection.execute(
            '''
            SELECT *
            FROM activity_logs
            ORDER BY id DESC
            LIMIT ?
            ''',
            (limit,)
        ).fetchall()

        return [dict(row) for row in rows]
