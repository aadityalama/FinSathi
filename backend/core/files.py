"""Helpers for writing sensitive files (backups, user reports)."""

import os
import subprocess
import sys
from pathlib import Path

PRIVATE_FILE_MODE = 0o600
PRIVATE_DIR_MODE = 0o700


def create_private_file(path):
    """Create a new file readable only by its owner and return a binary handle.

    O_EXCL makes the call fail with FileExistsError if the file already exists,
    so an existing backup or report is never overwritten.
    """
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, PRIVATE_FILE_MODE)
    return os.fdopen(fd, "wb")


def ensure_private_dir(path):
    path = Path(path)
    path.mkdir(mode=PRIVATE_DIR_MODE, parents=True, exist_ok=True)
    return path


def ownership_is_ignored(path):
    """Report whether the volume holding ``path`` ignores file ownership.

    On macOS, external drives are often mounted with "Ignore ownership on this
    volume" (``noowners``). There every file appears to belong to whoever is
    logged in, so chmod 600 does not stop other local accounts from reading
    the file.

    Returns True or False on macOS, and None when it cannot tell.
    """
    if sys.platform != "darwin":
        return None
    try:
        output = subprocess.run(
            ["/sbin/mount"], capture_output=True, text=True, timeout=5, check=True
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None

    target = str(Path(path).resolve())
    best_mount, best_options = "", ""
    for line in output.splitlines():
        # Format: "<device> on <mount point> (<options>)"
        if " on " not in line or "(" not in line:
            continue
        mount_point = line.split(" on ", 1)[1].rsplit(" (", 1)[0]
        options = line.rsplit("(", 1)[1]
        inside = target == mount_point or target.startswith(
            mount_point.rstrip("/") + "/"
        )
        if inside and len(mount_point) > len(best_mount):
            best_mount, best_options = mount_point, options
    if not best_mount:
        return None
    return "noowners" in best_options


def permission_notice(path):
    """A sentence describing how well the 0600 mode actually protects a file."""
    ignored = ownership_is_ignored(path)
    if ignored:
        return (
            "WARNING: this volume ignores file ownership, so the 0600 permission "
            "is NOT enforced. Other accounts on this Mac can read the file. Keep "
            "it on an encrypted volume or delete it when you are done."
        )
    if ignored is None:
        return (
            "Permission set to 0600 (owner only). Could not confirm that this "
            "volume enforces ownership."
        )
    return "Permission set to 0600 (owner only) and this volume enforces ownership."
