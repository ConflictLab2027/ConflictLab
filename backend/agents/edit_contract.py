"""Structured response contract for coding agents."""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, model_validator


MAX_EDITS = 4
MAX_FILE_CONTENT = 8000
MAX_TOTAL_CONTENT = 16000
MAX_RESPONSE_BYTES = 128 * 1024
MAX_PATH_LENGTH = 240
MAX_SUMMARY_LENGTH = 1000


class EditOperation(str, Enum):
    CREATE = "create"
    MODIFY = "modify"
    DELETE = "delete"


class FileEdit(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    operation: EditOperation

    path: str = Field(
        min_length=1,
        max_length=MAX_PATH_LENGTH,
    )

    content: str = Field(
        max_length=MAX_FILE_CONTENT,
    )

    @model_validator(mode="after")
    def validate_operation(self):

        if not self.path.strip():
            raise ValueError("File path cannot be empty")

        if chr(0) in self.path:
            raise ValueError("Null byte in file path")

        if chr(0) in self.content:
            raise ValueError("Null byte in file content")

        if self.operation == EditOperation.DELETE:
            if self.content != "":
                raise ValueError(
                    "Delete operation requires empty content"
                )

        return self


class AgentEditResponse(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    summary: str = Field(
        min_length=1,
        max_length=MAX_SUMMARY_LENGTH,
    )

    edits: list[FileEdit] = Field(
        min_length=1,
        max_length=MAX_EDITS,
    )

    @model_validator(mode="after")
    def validate_edits(self):

        if not self.summary.strip():
            raise ValueError("Summary cannot be empty")

        paths = [
            edit.path.replace(chr(92), "/").casefold()
            for edit in self.edits
        ]

        if len(paths) != len(set(paths)):
            raise ValueError("Duplicate file paths")

        total = sum(
            len(edit.content)
            for edit in self.edits
        )

        if total > MAX_TOTAL_CONTENT:
            raise ValueError(
                "Combined file content exceeds limit"
            )

        return self
