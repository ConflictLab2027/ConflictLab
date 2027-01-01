"""Offline snapshots of trusted local Conflict Lab state. Never replace existing storage."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import tempfile

from backend.config import settings
from backend.storage_lock import checked, exclusive

DB = "conflictlab.db"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(root):
    checked(root)
    if not root.is_dir():
        raise ValueError("Workspace storage unavailable.")
    files = {}
    pending = [root]
    while pending:
        folder = pending.pop()
        for path in folder.iterdir():
            checked(path)
            name = path.relative_to(root).as_posix()
            if path.is_dir():
                if path.name.startswith(("conflictlab_apply_", "conflictlab_reset_")):
                    raise ValueError("Resolve pending recovery first.")
                pending.append(path)
                files[name+"/"] = None
            elif path.is_file():
                files[name] = [digest(path), stat.S_IMODE(path.stat().st_mode)]
            else:
                raise ValueError("Only regular workspace files can be backed up.")
    return files


def copy_verified(source, target, entries):
    target.mkdir()
    for name in sorted(entries):
        src = checked(source/name)
        dest = checked(target/name)
        if not dest.is_relative_to(target) or not src.is_relative_to(source):
            raise ValueError("Unsafe storage entry.")
        if entries[name] is None:
            dest.mkdir()
        else:
            with src.open("rb") as incoming, dest.open("xb") as outgoing:
                shutil.copyfileobj(incoming, outgoing)
            shutil.copymode(src, dest)
    if inventory(target) != entries:
        raise ValueError("Snapshot did not match its manifest.")


def validate(db, old, work, new=None):
    if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)] or db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Database integrity check failed.")
    if db.execute("SELECT 1 FROM agent_tasks WHERE status NOT IN ('completed','failed','cancelled')").fetchone():
        raise ValueError("Wait for tasks to finish or recover before backup.")
    if db.execute("SELECT 1 FROM agent_edit_applications WHERE status IN ('applying','recovery_required')").fetchone():
        raise ValueError("Unresolved application recovery.")
    for table, query in (
        ("repositories", "SELECT id,id,'original',workspace_path FROM repositories"),
        ("agent_workspaces", "SELECT id,repository_id,agent_name,workspace_path FROM agent_workspaces"),
    ):
        for key, repo, kind, saved in db.execute(query).fetchall():
            if not re.fullmatch("[a-f0-9]{32}", repo) or kind not in ("original","agent_a","agent_b"):
                raise ValueError("Unexpected workspace identity.")
            if Path(saved) != old/kind/repo or not (work/kind/repo/".git").is_dir():
                raise ValueError("Repository registration does not match storage.")
            if new is not None:
                db.execute(f"UPDATE {table} SET workspace_path=? WHERE id=?", (str(new/kind/repo),key))


def stage(destination, *sources):
    checked(destination)
    if os.path.lexists(destination) or not destination.parent.is_dir():
        raise ValueError("Choose a new directory under an existing parent.")
    if any(destination.is_relative_to(s) for s in sources):
        raise ValueError("Choose a destination outside the source.")
    return Path(tempfile.mkdtemp(prefix=".conflictlab-incomplete-",dir=destination.parent))


def publish(folder, destination):
    if os.path.lexists(destination):
        raise FileExistsError(destination)
    # Both paths are sibling directories. Windows rename refuses an existing destination.
    if folder.parent != destination.parent or folder.resolve()!=folder or destination.resolve()!=destination:
        raise ValueError("Unexpected storage location.")
    folder.rename(destination)


def backup(database, work, dest):
    checked(database)
    checked(work)
    if not database.is_file():
        raise ValueError("Start Conflict Lab once before backing up.")
    with exclusive(database):
        entries = inventory(work)
        tmp = stage(dest, work, database.parent)
        dbfile = tmp/DB
        with closing(sqlite3.connect(database.as_uri()+"?mode=ro",uri=True)) as source:
            with closing(sqlite3.connect(dbfile)) as db:
                source.backup(db)
                validate(db, work, work)
        copy_verified(work, tmp/"workspaces", entries)
        if inventory(work) != entries:
            raise ValueError("Workspace changed during backup.")
        manifest = dict(schema="conflictlab.backup.v1", workspace=str(work), sqlite=digest(dbfile), entries=entries)
        index = tmp/"manifest.json"
        index.write_bytes(json.dumps(manifest,sort_keys=True,indent=2).encode())
        receipt = digest(index)
        publish(tmp,dest)
        return receipt


def restore(source, dest, receipt):
    checked(source)
    index = checked(source/"manifest.json")
    dbfile = checked(source/DB)
    if digest(index) != receipt:
        raise ValueError("Backup digest mismatch.")
    manifest = json.loads(index.read_bytes())
    entries = inventory(source/"workspaces")
    if (manifest["schema"] != "conflictlab.backup.v1" or digest(dbfile) != manifest["sqlite"]
            or entries != manifest["entries"]):
        raise ValueError("Backup contents have changed.")
    tmp = stage(dest,source,settings.workspaces_dir,settings.database_path.parent)
    copy_verified(source/"workspaces",tmp/"workspaces",entries)
    (tmp/"data").mkdir()
    target = tmp/"data"/DB
    shutil.copyfile(dbfile,target)
    if digest(target)!=manifest["sqlite"]:
        raise ValueError("Database copy changed.")
    with closing(sqlite3.connect(target)) as db:
        with db:
            db.execute("PRAGMA foreign_keys=ON")
            validate(db,Path(manifest["workspace"]),tmp/"workspaces",dest/"workspaces")
            validate(db,dest/"workspaces",tmp/"workspaces")
    publish(tmp,dest)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="action",required=True)
    create=commands.add_parser("backup")
    create.add_argument("output",type=Path)
    recover=commands.add_parser("restore")
    recover.add_argument("source",type=Path)
    recover.add_argument("output",type=Path)
    recover.add_argument("--sha256",required=True)
    args=parser.parse_args()
    if args.action=="backup":
        print("Manifest SHA-256",backup(settings.database_path,settings.workspaces_dir,args.output))
    else:
        restore(args.source,args.output,args.sha256)
        print("Restored separate storage",args.output)
