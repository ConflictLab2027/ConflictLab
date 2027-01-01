"""Safe ZIP repository importing for Conflict Lab."""

import shutil
import stat
import tempfile
import zipfile

from pathlib import Path, PurePosixPath

from backend.services.repository_service import (
    import_local_project, is_link,
    RepositoryImportError,
    MAX_FILES,
    MAX_BYTES,
)


def import_zip_repository(zip_path: str) -> dict:
    """Validate and import a Python ZIP repository."""

    if "\0" in zip_path or zip_path.replace("/", "\\").startswith("\\\\"):
        raise RepositoryImportError("Use a local ZIP file.")
    archive = Path(zip_path).expanduser()

    if not archive.is_absolute():
        raise RepositoryImportError(
            "An absolute ZIP file path is required."
        )

    if not archive.is_file():
        raise RepositoryImportError(
            "ZIP file does not exist."
        )

    if archive.stat().st_nlink != 1 or any(is_link(p) for p in (archive, *archive.parents)):
        raise RepositoryImportError("Linked ZIP files are not supported.")

    if archive.suffix.lower() != ".zip":
        raise RepositoryImportError(
            "Only ZIP archives are supported."
        )

    if not zipfile.is_zipfile(archive):
        raise RepositoryImportError(
            "Invalid ZIP archive."
        )

    with tempfile.TemporaryDirectory() as temporary:
        extraction = Path(temporary) / "repository"
        extraction.mkdir()

        with zipfile.ZipFile(archive, "r") as zipped:

            members = zipped.infolist()

            if len(members) > MAX_FILES:
                raise RepositoryImportError(
                    "Archive exceeds the entry limit."
                )

            if sum(m.file_size for m in members) > MAX_BYTES:
                raise RepositoryImportError(
                    "Archive exceeds the extraction size limit."
                )

            seen = set()
            extracted_bytes = 0

            for member in members:

                name = member.filename.replace("\\", "/")
                relative = PurePosixPath(name)

                if (
                    not relative.parts
                    or relative.is_absolute()
                    or ".." in relative.parts
                    or any(":" in part for part in relative.parts)
                ):
                    raise RepositoryImportError(
                        "Unsafe archive path detected."
                    )

                for part in relative.parts:
                    if (
                        part.endswith((" ", "."))
                        or any(c in part for c in '<>"|?*')
                        or any(ord(c) < 32 for c in part)
                        or Path(part).is_reserved()
                    ):
                        raise RepositoryImportError(
                            "Invalid archive filename."
                        )

                mode = member.external_attr >> 16

                if stat.S_ISLNK(mode):
                    raise RepositoryImportError(
                        "Symbolic links are not supported."
                    )

                if member.flag_bits & 1:
                    raise RepositoryImportError(
                        "Encrypted archives are not supported."
                    )

                key = relative.as_posix().casefold()

                if key in seen:
                    raise RepositoryImportError(
                        "Duplicate archive path detected."
                    )

                seen.add(key)

                destination = extraction.joinpath(*relative.parts)

                if not destination.resolve().is_relative_to(
                    extraction.resolve()
                ):
                    raise RepositoryImportError(
                        "Archive path escapes extraction directory."
                    )

                if member.is_dir():
                    destination.mkdir(parents=True, exist_ok=True)
                    continue

                destination.parent.mkdir(
                    parents=True, exist_ok=True
                )

                with zipped.open(member) as incoming:
                    with destination.open("xb") as outgoing:
                        while chunk := incoming.read(65536):
                            extracted_bytes += len(chunk)

                            if extracted_bytes > MAX_BYTES:
                                raise RepositoryImportError(
                                    "Extraction size limit exceeded."
                                )

                            outgoing.write(chunk)

        children = list(extraction.iterdir())

        if len(children) == 1 and children[0].is_dir():
            source = children[0]
        else:
            source = extraction

        result = import_local_project(str(source))
        result["name"] = archive.stem
        result["source_type"] = "zip"

        return result
