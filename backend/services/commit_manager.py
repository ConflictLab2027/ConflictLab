"""Coordinate independent Git commits and persistent metadata."""

from backend.database import get_connection

from backend.services.repository_database import get_repository
from backend.services.baseline_database import get_baseline
from backend.services.baseline_service import verify_baseline
from backend.services.workspace_database import get_agent_workspace

from backend.services.agent_commit_service import (
    AgentCommitError,
    COMMIT_LOCK,
    create_agent_commit,
    validate_commit_workspace,
    git_text,
)

from backend.services.commit_database import (
    initialize_commit_database,
    insert_agent_commit,
    list_agent_commits,
    get_agent_commit,
)

from backend.agents.recovery_guard import (
    RecoveryGuardError,
    ensure_mutations_allowed,
)


def get_commit_context(project_id, agent_name):

    if agent_name not in {"agent_a", "agent_b"}:
        raise AgentCommitError("Unsupported agent.")

    repository = get_repository(project_id)

    if repository is None:
        raise AgentCommitError("Repository not found.")

    baseline = get_baseline(repository["id"])

    if baseline is None:
        raise AgentCommitError("Baseline not found.")

    workspace = get_agent_workspace(
        repository["id"], agent_name
    )

    if workspace is None:
        raise AgentCommitError("Agent workspace not found.")

    if (
        workspace["baseline_commit"] != baseline["commit_id"]
        or workspace["baseline_hash"] != baseline["manifest_hash"]
    ):
        raise AgentCommitError("Workspace baseline mismatch.")

    return repository, baseline, workspace


def save_independent_commit(project_id, agent_name, message):

    initialize_commit_database()

    with COMMIT_LOCK:

        try:
            ensure_mutations_allowed()

        except RecoveryGuardError as error:
            raise AgentCommitError(
                str(error)
            ) from error

        repository, baseline, workspace = get_commit_context(
            project_id, agent_name
        )

        root = validate_commit_workspace(workspace)

        if not verify_baseline(
            repository["workspace_path"], baseline
        )["integrity_valid"]:
            raise AgentCommitError(
                "Original baseline integrity verification failed."
            )

        history = list_agent_commits(workspace["id"])

        expected_head = (
            history[0]["commit_id"]
            if history else baseline["commit_id"]
        )

        actual_head = git_text(root, "rev-parse", "HEAD")

        if actual_head != expected_head:
            raise AgentCommitError(
                "Git history and stored commit metadata differ."
            )

        commit = create_agent_commit(workspace, message)


        try:

            with get_connection() as connection:

                insert_agent_commit(connection, commit)

                connection.execute("""
                    UPDATE agent_workspaces
                    SET updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (workspace["id"],))

                connection.execute("""
                    INSERT INTO activity_logs (
                        project_id, action, message, level
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    project_id,
                    "AGENT_COMMIT_CREATED",
                    agent_name + " created commit "
                    + commit["commit_id"][:12],
                    "INFO",
                ))

        except Exception:
            # COMMIT can succeed even when its acknowledgement is lost.
            # Never move the branch back unless absence is confirmed.
            try:
                stored = get_agent_commit(workspace["id"], commit["commit_id"])
            except Exception as lookup_error:
                raise AgentCommitError(
                    "Commit persistence uncertain. Manual recovery required."
                ) from lookup_error

            if stored is None:
                try:
                    git_text(
                        root,
                        "update-ref",
                        "refs/heads/" + commit["branch_name"],
                        commit["parent_commit"],
                        commit["commit_id"],
                    )
                except Exception as rollback_error:
                    raise AgentCommitError(
                        "Git rollback requires manual recovery."
                    ) from rollback_error
                raise

            if (
                any(stored.get(k) != v for k, v in commit.items())
                or git_text(root, "rev-parse", "HEAD") != commit["commit_id"]
            ):
                raise AgentCommitError("Inconsistent commit outcome. Recovery required.")

        git_text(
            root,
            "read-tree",
            commit["commit_id"],
        )

        return get_agent_commit(
            workspace["id"], commit["commit_id"]
        )


def get_commit_history(project_id, agent_name):

    initialize_commit_database()

    repository, baseline, workspace = get_commit_context(
        project_id, agent_name
    )

    with COMMIT_LOCK:

        root = validate_commit_workspace(workspace)

        commits = list_agent_commits(workspace["id"])

        head = git_text(root, "rev-parse", "HEAD")

        expected_head = (
            commits[0]["commit_id"]
            if commits else baseline["commit_id"]
        )

        return {
            "project_id": project_id,
            "repository_id": repository["id"],
            "agent_name": agent_name,
            "branch_name": workspace["branch_name"],
            "baseline_commit": baseline["commit_id"],
            "head_commit": head,
            "history_consistent": head == expected_head,
            "commit_count": len(commits),
            "commits": commits,
        }
