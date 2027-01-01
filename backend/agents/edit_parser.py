"""Strict parser for structured coding-agent responses."""

import ast
import json
import re

from pydantic import ValidationError

from backend.agents.edit_contract import (
    AgentEditResponse,
    EditOperation,
    MAX_RESPONSE_BYTES,
)


class InvalidAgentResponse(ValueError):
    pass


class NoEditsProposed(InvalidAgentResponse):
    pass


def reject_duplicate_keys(pairs):

    result = {}

    for key, value in pairs:
        if key in result:
            raise InvalidAgentResponse(
                "Duplicate JSON key: " + key
            )

        result[key] = value

    return result


def reject_constant(value):
    raise InvalidAgentResponse(
        "Invalid JSON constant: " + value
    )


def validate_relative_path(path):

    if path != path.strip():
        raise InvalidAgentResponse(
            "Leading or trailing path whitespace"
        )

    if chr(92) in path:
        raise InvalidAgentResponse(
            "Use forward slashes in file paths"
        )

    if path.startswith("/"):
        raise InvalidAgentResponse(
            "Absolute paths are prohibited"
        )

    parts = path.split("/")

    blocked_names = {
        ".git", ".env", ".ssh",
        ".idea", ".vscode", "__pycache__",
        "credentials.json", "secrets.json",
        "id_rsa", "id_ed25519",
    }

    blocked_extensions = {
        ".pem", ".key", ".pfx", ".p12",
    }

    reserved_names = {
        "CON", "PRN", "AUX", "NUL",
        *{f"COM{i}" for i in range(1, 10)},
        *{f"LPT{i}" for i in range(1, 10)},
    }

    for part in parts:

        if part in ("", ".", ".."):
            raise InvalidAgentResponse(
                "Invalid path component"
            )

        if part.endswith((" ", ".")):
            raise InvalidAgentResponse(
                "Invalid Windows path ending"
            )

        if any(
            ord(char) < 32 or ord(char) == 127
            for char in part
        ):
            raise InvalidAgentResponse(
                "Control character in path"
            )

        if re.search(r'[<>:"|?*]', part):
            raise InvalidAgentResponse(
                "Invalid Windows path character"
            )

        if part.split(".")[0].strip().upper() in reserved_names:
            raise InvalidAgentResponse(
                "Reserved Windows filename"
            )

        lower = part.casefold()

        if lower in blocked_names:
            raise InvalidAgentResponse(
                "Protected file or directory"
            )

        if lower.startswith(".env."):
            raise InvalidAgentResponse(
                "Protected environment file"
            )

        if any(
            lower.endswith(ext)
            for ext in blocked_extensions
        ):
            raise InvalidAgentResponse(
                "Protected file extension"
            )


def parse_agent_response(raw):

    if not isinstance(raw, str):
        raise InvalidAgentResponse(
            "Response must be text"
        )

    try:
        size = len(raw.encode("utf-8"))
    except UnicodeError as error:
        raise InvalidAgentResponse(
            "Invalid response encoding"
        ) from error

    if size > MAX_RESPONSE_BYTES:
        raise InvalidAgentResponse(
            "Response exceeds byte limit"
        )

    try:
        data = json.loads(
            raw,
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_constant,
        )

        if (
            isinstance(data, dict)
            and set(data) == {"summary", "edits"}
            and isinstance(data["summary"], str)
            and data["summary"].strip()
            and len(data["summary"]) <= 1000
            and data["edits"] == []
        ):
            raise NoEditsProposed(
                data["summary"]
            )

        response = AgentEditResponse.model_validate_json(
            raw
        )

        for edit in response.edits:

            validate_relative_path(edit.path)

            edit.content.encode("utf-8")

            if (
                edit.operation != EditOperation.DELETE
                and edit.path.casefold().endswith(".py")
            ):
                ast.parse(
                    edit.content,
                    filename=edit.path,
                )

        return response

    except InvalidAgentResponse:
        raise

    except (
        ValueError,
        TypeError,
        SyntaxError,
        ValidationError,
        RecursionError,
        UnicodeError,
    ) as error:
        raise InvalidAgentResponse(
            "Invalid structured agent response"
        ) from error
