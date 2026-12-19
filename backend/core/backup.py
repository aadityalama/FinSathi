"""Consistent SQLite backups using SQLite's online backup API.

Copying db.sqlite3 with ``cp`` while runserver is writing can produce a
corrupt file. ``sqlite3.Connection.backup()`` copies the database page by page
under SQLite's own locking, so the result is a consistent snapshot even while
the app is running.
"""

import re
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .files import PRIVATE_FILE_MODE, create_private_file, ensure_private_dir

BACKUP_PREFIX = "finsathi-"
BACKUP_SUFFIX = ".sqlite3"
# Only files matching this exact pattern are ever considered for pruning.
BACKUP_NAME_RE = re.compile(r"^finsathi-\d{8}-\d{6}(?:-\d+)?\.sqlite3$")


class BackupError(Exception):
    pass


@dataclass
class BackupResult:
    path: Path
    size_bytes: int
    integrity: str
    table_counts: dict = field(default_factory=dict)
    pruned: list = field(default_factory=list)


def _reserve_backup_path(output_dir, now):
    """Create an empty, private, uniquely named file and return its path."""
    stamp = now.strftime("%Y%m%d-%H%M%S")
    for attempt in range(100):
        suffix = "" if attempt == 0 else f"-{attempt}"
        candidate = output_dir / f"{BACKUP_PREFIX}{stamp}{suffix}{BACKUP_SUFFIX}"
        try:
            with create_private_file(candidate):
                return candidate
        except FileExistsError:
            continue
    raise BackupError(f"Could not find a free backup file name in {output_dir}.")


def table_row_counts(conn):
    tables = [
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
    ]
    # Table names come from sqlite_master itself; quoting guards odd names.
    return {
        name: conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
        for name in tables
    }


def integrity_check(path):
    """Run PRAGMA integrity_check on a file, opened read-only."""
    conn = sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True)
    try:
        rows = conn.execute("PRAGMA integrity_check").fetchall()
        return "; ".join(row[0] for row in rows)
    finally:
        conn.close()


def backup_sqlite(source_path, output_dir, keep=None, now=None):
    """Back up ``source_path`` into ``output_dir`` and verify the copy.

    The source is opened read-only. The backup is written to a brand-new file
    (never overwriting anything), checked with PRAGMA integrity_check and
    deleted again if the check fails. When ``keep`` is given, only the oldest
    files matching BACKUP_NAME_RE are pruned, never the new backup.
    """
    source_path = Path(source_path)
    if not source_path.is_file():
        raise BackupError(f"Database file not found: {source_path}")

    output_dir = ensure_private_dir(output_dir)
    target = _reserve_backup_path(output_dir, now or datetime.now())

    try:
        source = sqlite3.connect(
            f"file:{source_path.as_posix()}?mode=ro", uri=True, timeout=10
        )
        try:
            dest = sqlite3.connect(target)
            try:
                source.backup(dest)
                counts = table_row_counts(dest)
            finally:
                dest.close()
        finally:
            source.close()

        integrity = integrity_check(target)
        if integrity != "ok":
            raise BackupError(f"Backup failed its integrity check: {integrity}")
    except (sqlite3.Error, OSError, BackupError) as exc:
        target.unlink(missing_ok=True)
        if isinstance(exc, BackupError):
            raise
        raise BackupError(f"Backup failed: {exc}") from exc

    target.chmod(PRIVATE_FILE_MODE)
    pruned = prune_backups(output_dir, keep, protect=target) if keep else []
    return BackupResult(
        path=target,
        size_bytes=target.stat().st_size,
        integrity=integrity,
        table_counts=counts,
        pruned=pruned,
    )


def prune_backups(output_dir, keep, protect):
    """Delete the oldest FinSathi backups so that ``keep`` remain."""
    if keep < 1:
        raise BackupError("--keep must be at least 1.")
    backups = sorted(
        (p for p in Path(output_dir).iterdir() if p.is_file() and BACKUP_NAME_RE.match(p.name)),
        key=lambda p: p.name,  # names start with a sortable timestamp
    )
    excess = backups[: max(len(backups) - keep, 0)]
    removed = []
    for path in excess:
        if path == protect:
            continue
        path.unlink()
        removed.append(path)
    return removed
