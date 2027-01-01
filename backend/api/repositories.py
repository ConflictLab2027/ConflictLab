from backend.services.repository_protection import (
    protect_original_repository,
    get_protection_status,
    RepositoryProtectionError,
)

from backend.services.workspace_cleanup import remove_managed_workspace
from backend.services.baseline_service import (
    create_baseline,
    verify_baseline,
)

from backend.services.baseline_database import (
    initialize_baseline_database,
    insert_baseline,
)

from backend.services.git_service import initialize_git, GitServiceError
"""Repository management API for Conflict Lab."""

import shutil
import sqlite3

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.database import get_connection
from backend.services.repository_service import (
    import_local_project,
    RepositoryImportError,
)
from backend.services.repository_database import (
    initialize_repository_database,
    get_repository,
)


router = APIRouter(
    prefix="/api/repositories",
    tags=["Repositories"],
)


class LocalRepositoryImport(BaseModel):
    project_id: int = Field(gt=0)
    source_path: str = Field(min_length=1, max_length=4096)


@router.post("/import/local", status_code=201)
def import_local(request: LocalRepositoryImport):

    initialize_baseline_database()

    with get_connection() as connection:
        project = connection.execute(
            "SELECT id FROM projects WHERE id = ?",
            (request.project_id,),
        ).fetchone()

    if project is None:
        raise HTTPException(404, "Project not found.")

    if get_repository(request.project_id):
        raise HTTPException(
            409,
            "This project already has an imported repository.",
        )

    try:
        result = import_local_project(request.source_path)
        try:
            initialize_git(result["workspace_path"])

            baseline = create_baseline(result["workspace_path"])

            verification = verify_baseline(
                result["workspace_path"],
                baseline,
            )

            if not verification["integrity_valid"]:
                raise RepositoryImportError(
                    "Baseline integrity verification failed."
                )

            protect_original_repository(
                {
                    "id": result["repository_id"],
                    "workspace_path": result["workspace_path"],
                },
                baseline,
            )
        except Exception as error:
            remove_managed_workspace(result["workspace_path"])
            raise RepositoryImportError(
                "Git initialization, baseline capture or protection failed."
            ) from error

    except RepositoryImportError as error:
        raise HTTPException(400, str(error)) from error

    except OSError as error:
        raise HTTPException(
            400, "Unable to read or copy repository files."
        ) from error

    try:
        with get_connection() as connection:

            connection.execute("""
                INSERT INTO repositories (
                    id, project_id, name,
                    source_type, workspace_path,
                    file_count, python_file_count,
                    total_bytes, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                result["repository_id"],
                request.project_id,
                result["name"],
                "local",
                result["workspace_path"],
                result["file_count"],
                result["python_file_count"],
                result["total_bytes"],
                "imported",
            ))

            insert_baseline(
                connection,
                result["repository_id"],
                baseline,
            )

            connection.execute("""
                UPDATE projects
                SET status = 'imported',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (request.project_id,))

            connection.execute("""
                INSERT INTO activity_logs (
                    project_id, action, message
                )
                VALUES (?, ?, ?)
            """, (
                request.project_id,
                "REPOSITORY_IMPORTED",
                f"Local repository imported: {result['name']}",
            ))

    except sqlite3.IntegrityError as error:
        remove_managed_workspace(result["workspace_path"])

        raise HTTPException(
            409, "Repository association failed."
        ) from error

    except Exception:
        remove_managed_workspace(result["workspace_path"])
        raise

    return get_repository(request.project_id)


@router.get("/project/{project_id}")
def repository_details(project_id: int):

    initialize_baseline_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(
            404, "No repository imported for this project."
        )

    return repository


from backend.services.zip_repository_service import (
    import_zip_repository,
)

import zipfile


class ZipRepositoryImport(BaseModel):
    project_id: int = Field(gt=0)
    zip_path: str = Field(min_length=1, max_length=4096)


@router.post("/import/zip", status_code=201)
def import_zip(request: ZipRepositoryImport):

    initialize_baseline_database()

    with get_connection() as connection:
        project = connection.execute(
            "SELECT id FROM projects WHERE id = ?",
            (request.project_id,),
        ).fetchone()

    if project is None:
        raise HTTPException(404, "Project not found.")

    if get_repository(request.project_id):
        raise HTTPException(
            409,
            "This project already has an imported repository.",
        )

    try:
        result = import_zip_repository(request.zip_path)
        try:
            initialize_git(result["workspace_path"])

            baseline = create_baseline(result["workspace_path"])

            verification = verify_baseline(
                result["workspace_path"],
                baseline,
            )

            if not verification["integrity_valid"]:
                raise RepositoryImportError(
                    "Baseline integrity verification failed."
                )

            protect_original_repository(
                {
                    "id": result["repository_id"],
                    "workspace_path": result["workspace_path"],
                },
                baseline,
            )
        except Exception as error:
            remove_managed_workspace(result["workspace_path"])
            raise RepositoryImportError(
                "Git initialization, baseline capture or protection failed."
            ) from error

    except RepositoryImportError as error:
        raise HTTPException(400, str(error)) from error

    except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as error:
        raise HTTPException(
            400, "Unable to read or extract ZIP archive."
        ) from error

    try:
        with get_connection() as connection:

            connection.execute("""
                INSERT INTO repositories (
                    id, project_id, name,
                    source_type, workspace_path,
                    file_count, python_file_count,
                    total_bytes, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                result["repository_id"],
                request.project_id,
                result["name"],
                "zip",
                result["workspace_path"],
                result["file_count"],
                result["python_file_count"],
                result["total_bytes"],
                "imported",
            ))

            insert_baseline(
                connection,
                result["repository_id"],
                baseline,
            )

            connection.execute("""
                UPDATE projects
                SET status = 'imported',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (request.project_id,))

            connection.execute("""
                INSERT INTO activity_logs (
                    project_id, action, message
                )
                VALUES (?, ?, ?)
            """, (
                request.project_id,
                "REPOSITORY_IMPORTED",
                f"ZIP repository imported: {result['name']}",
            ))

    except sqlite3.IntegrityError as error:
        remove_managed_workspace(result["workspace_path"])

        raise HTTPException(
            409, "Repository association failed."
        ) from error

    except Exception:
        remove_managed_workspace(result["workspace_path"])
        raise

    return get_repository(request.project_id)


from backend.services.git_repository_service import (
    import_git_repository,
)


class GitRepositoryImport(BaseModel):
    project_id: int = Field(gt=0)
    repository_url: str = Field(min_length=1, max_length=2048)


@router.post("/import/git", status_code=201)
def import_git(request: GitRepositoryImport):

    initialize_baseline_database()

    with get_connection() as connection:
        project = connection.execute(
            "SELECT id FROM projects WHERE id = ?",
            (request.project_id,),
        ).fetchone()

    if project is None:
        raise HTTPException(404, "Project not found.")

    if get_repository(request.project_id):
        raise HTTPException(
            409,
            "This project already has an imported repository.",
        )

    try:
        result = import_git_repository(request.repository_url)
        try:
            initialize_git(result["workspace_path"])

            baseline = create_baseline(result["workspace_path"])

            verification = verify_baseline(
                result["workspace_path"],
                baseline,
            )

            if not verification["integrity_valid"]:
                raise RepositoryImportError(
                    "Baseline integrity verification failed."
                )

            protect_original_repository(
                {
                    "id": result["repository_id"],
                    "workspace_path": result["workspace_path"],
                },
                baseline,
            )
        except Exception as error:
            remove_managed_workspace(result["workspace_path"])
            raise RepositoryImportError(
                "Git initialization, baseline capture or protection failed."
            ) from error

    except RepositoryImportError as error:
        raise HTTPException(400, str(error)) from error

    except OSError as error:
        raise HTTPException(
            400, "Unable to import Git repository."
        ) from error

    try:
        with get_connection() as connection:

            connection.execute("""
                INSERT INTO repositories (
                    id, project_id, name,
                    source_type, workspace_path,
                    file_count, python_file_count,
                    total_bytes, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                result["repository_id"],
                request.project_id,
                result["name"],
                "git",
                result["workspace_path"],
                result["file_count"],
                result["python_file_count"],
                result["total_bytes"],
                "imported",
            ))

            insert_baseline(
                connection,
                result["repository_id"],
                baseline,
            )

            connection.execute("""
                UPDATE projects
                SET status = 'imported',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (request.project_id,))

            connection.execute("""
                INSERT INTO activity_logs (
                    project_id, action, message
                )
                VALUES (?, ?, ?)
            """, (
                request.project_id,
                "REPOSITORY_IMPORTED",
                f"Git repository imported: {result['name']}",
            ))

    except sqlite3.IntegrityError as error:

        remove_managed_workspace(result["workspace_path"])

        raise HTTPException(
            409, "Repository association failed."
        ) from error

    except Exception:

        remove_managed_workspace(result["workspace_path"])

        raise

    return get_repository(request.project_id)


from backend.services.git_service import (
    validate_workspace,
    run_git,
)


@router.get("/project/{project_id}/git-status")
def repository_git_status(project_id: int):

    initialize_baseline_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(404, "Repository not found.")

    try:
        workspace = validate_workspace(
            repository["workspace_path"]
        )

        metadata = workspace / ".git"

        if not metadata.exists():
            return {
                "git_initialized": False,
                "branch": None,
            }

        from backend.services.repository_service import is_link

        if not metadata.is_dir() or is_link(metadata):
            raise GitServiceError("Invalid Git metadata.")

        from pathlib import Path

        actual_root = Path(
            run_git(workspace, "rev-parse", "--show-toplevel")
        ).resolve()

        if actual_root != workspace:
            raise GitServiceError("Git root mismatch.")

        branch = run_git(
            workspace, "symbolic-ref", "--short", "HEAD"
        )

        return {
            "git_initialized": True,
            "branch": branch,
        }

    except (GitServiceError, OSError) as error:
        raise HTTPException(
            400, "Unable to verify Git status."
        ) from error

from backend.services.baseline_database import get_baseline
from backend.services.baseline_service import BaselineError


@router.get("/project/{project_id}/baseline")
def repository_baseline(project_id: int):

    initialize_baseline_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(404, "Repository not found.")

    baseline = get_baseline(repository["id"])

    if baseline is None:
        raise HTTPException(404, "Baseline not found.")

    return {
        "repository_id": repository["id"],
        "commit_id": baseline["commit_id"],
        "tree_id": baseline["tree_id"],
        "baseline_tag": baseline["baseline_tag"],
        "manifest_hash": baseline["manifest_hash"],
        "file_count": baseline["file_count"],
        "total_bytes": baseline["total_bytes"],
        "created_at": baseline["created_at"],
        "status": "captured",
    }


@router.get("/project/{project_id}/baseline/verify")
def repository_baseline_verification(project_id: int):

    initialize_baseline_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(404, "Repository not found.")

    baseline = get_baseline(repository["id"])

    if baseline is None:
        raise HTTPException(404, "Baseline not found.")

    try:

        return verify_baseline(
            repository["workspace_path"],
            baseline,
        )

    except (BaselineError, GitServiceError, OSError) as error:

        raise HTTPException(
            409,
            "Unable to verify repository baseline."
        ) from error

@router.get("/project/{project_id}/protection")
def repository_protection_status(project_id: int):

    initialize_baseline_database()

    repository = get_repository(project_id)

    if repository is None:
        raise HTTPException(404, "Repository not found.")

    baseline = get_baseline(repository["id"])

    if baseline is None:
        raise HTTPException(404, "Baseline not found.")

    try:
        return get_protection_status(repository, baseline)

    except (
        RepositoryProtectionError,
        BaselineError,
        GitServiceError,
        OSError,
    ) as error:

        raise HTTPException(
            409,
            "Repository protection could not be verified."
        ) from error
