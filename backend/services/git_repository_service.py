"""Git repository importing for Conflict Lab."""

import os
import shutil
import subprocess
import tempfile
import re

from pathlib import Path
from urllib.parse import urlsplit

from backend.services.repository_service import (
    import_local_project,
    RepositoryImportError,
)

CLONE_TIMEOUT = 120


def validate_git_url(repository_url: str) -> str:
    """Accept supported public GitHub HTTPS repository URLs."""

    url = repository_url.strip()

    try:
        parsed = urlsplit(url)
    except ValueError as error:
        raise RepositoryImportError("Invalid Git URL.") from error

    if parsed.scheme != "https":
        raise RepositoryImportError(
            "Only HTTPS Git repository URLs are supported."
        )

    if parsed.netloc.lower() != "github.com":
        raise RepositoryImportError(
            "Only public GitHub repositories are currently supported."
        )

    if parsed.query or parsed.fragment:
        raise RepositoryImportError(
            "Repository URLs cannot contain queries or fragments."
        )

    if not re.fullmatch(
        r"/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+/?",
        parsed.path,
    ):
        raise RepositoryImportError(
            "Enter a valid GitHub repository URL."
        )

    owner, name = parsed.path.strip("/").split("/")
    name = name.removesuffix(".git")

    if name in ("", ".", ".."):
        raise RepositoryImportError("Invalid repository name.")

    return f"https://github.com/{owner}/{name}.git"


def import_git_repository(repository_url: str) -> dict:
    """Clone and import a supported Python Git repository."""

    url = validate_git_url(repository_url)

    git = shutil.which("git")

    if not git:
        raise RepositoryImportError("Git is not installed.")

    with tempfile.TemporaryDirectory() as temporary:

        destination = Path(temporary) / "repository"

        environment = os.environ.copy()

        for key in list(environment):
            if key.startswith("GIT_"):
                environment.pop(key)

        environment["GIT_TERMINAL_PROMPT"] = "0"
        environment["GIT_CONFIG_NOSYSTEM"] = "1"
        environment["GIT_CONFIG_GLOBAL"] = os.devnull

        command = [
            git,
            "-c", "credential.helper=",
            "-c", "http.followRedirects=false",
            "-c", "core.hooksPath=" + os.devnull,
            "-c", "protocol.allow=never",
            "-c", "protocol.https.allow=always",
            "clone",
            "--depth", "1",
            "--single-branch",
            "--no-tags",
            "--no-recurse-submodules",
            "--",
            url,
            str(destination),
        ]

        try:
            subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=CLONE_TIMEOUT,
                check=True,
                env=environment,
                shell=False,
            )

        except subprocess.TimeoutExpired as error:
            raise RepositoryImportError(
                "Git clone exceeded the time limit."
            ) from error

        except subprocess.CalledProcessError as error:
            raise RepositoryImportError(
                "Unable to clone the public Git repository."
            ) from error

        except OSError as error:
            raise RepositoryImportError(
                "Unable to execute Git."
            ) from error

        result = import_local_project(str(destination))

        result["name"] = url.rsplit("/", 1)[-1].removesuffix(".git")
        result["source_type"] = "git"

        return result
