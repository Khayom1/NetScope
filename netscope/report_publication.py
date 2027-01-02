"""Create-only publication of sealed-by-convention, fully written local bytes.

Requires Linux anonymous temporary files, linkat(AT_SYMLINK_FOLLOW) through
the trusted process fd directory and directory fsync. Never falls back to
named temporary paths, os.replace(), or a check-then-open writer.
"""
import errno
import os
import stat
import sys
from contextlib import ExitStack
from pathlib import Path


class PublishedButUnconfirmedError(OSError):
    """Publication succeeded but a post-publication sync/cleanup failed."""


def validate_new_name(raw: str) -> None:
    if not raw or raw.split("/")[-1] in ("", ".", "..") or ".." in raw.split("/"):
        raise ValueError("A new report needs a filename and a path without '..'.")


def _supported() -> bool:
    return (
        sys.platform.startswith("linux")
        and all(hasattr(os, option) for option in ("O_TMPFILE", "O_DIRECTORY", "O_NOFOLLOW"))
        and all(fn in os.supports_dir_fd for fn in (os.open, os.link, os.stat))
        and os.link in os.supports_follow_symlinks
    )


def _parent_fd(path: Path) -> int:
    # Hold each opened directory until its child is open. A later rename
    # cannot retarget a descriptor to a replacement directory or symlink.
    flags = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
    fd = os.open(path.anchor or ".", flags)
    try:
        for part in path.parent.parts:
            if part == path.anchor:
                continue
            child = os.open(part, flags, dir_fd=fd)
            old, fd = fd, child
            os.close(old)
        return fd
    except BaseException:
        os.close(fd)
        raise


def _open_stage(parent: int) -> int:
    try:
        return os.open(".", os.O_TMPFILE | os.O_RDWR, 0o600, dir_fd=parent)
    except OSError as exc:
        if exc.errno in (errno.EOPNOTSUPP, errno.ENOSYS, errno.EISDIR, errno.EINVAL):
            raise OSError(errno.ENOTSUP, "Create-only save needs anonymous temporary file support.") from exc
        raise


def _write_synced(stage: int, payload: bytes) -> None:
    # Explicit writer close precedes the commit. The stage descriptor retains
    # the anonymous inode but is never used to write after this point.
    fd = os.dup(stage)
    try:
        writer_file = os.fdopen(fd, "wb", buffering=0, closefd=False)
    except BaseException:
        os.close(fd)
        raise
    with ExitStack() as handles:
        handles.callback(os.close, fd)
        writer = handles.enter_context(writer_file)
        remaining = memoryview(payload)
        while remaining:
            wrote = writer.write(remaining)
            if not wrote or wrote <= 0 or wrote > len(remaining):
                raise OSError(errno.EIO, "Incomplete report write.")
            remaining = remaining[wrote:]
        os.fsync(writer.fileno())


def _publish(stage: int, proc: int, parent: int, name: str) -> None:
    os.link(str(stage), name, src_dir_fd=proc, dst_dir_fd=parent, follow_symlinks=True)


def publish_new_bytes(path: Path, payload: bytes) -> None:
    """Commit by creating a hard link; an existing name is always an error."""
    validate_new_name(str(path))
    if not _supported():
        raise OSError(errno.ENOTSUP, "Create-only save is unavailable on this platform.")
    committed = False
    try:
        with ExitStack() as cleanup:
            parent = _parent_fd(path)
            cleanup.callback(os.close, parent)
            # Early rejection is an optimization only. The final link, not this
            # inspection, atomically arbitrates concurrent creations.
            try:
                os.stat(path.name, dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                raise FileExistsError(errno.EEXIST, "Destination exists; nothing was changed.", path.name)
            try:
                proc = os.open("/proc/self/fd", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            except (FileNotFoundError, NotADirectoryError) as exc:
                raise OSError(errno.ENOTSUP, "Create-only save needs the process fd directory.") from exc
            cleanup.callback(os.close, proc)
            stage = _open_stage(parent)
            cleanup.callback(os.close, stage)
            _write_synced(stage, payload)
            info = os.fstat(stage)
            if (
                not stat.S_ISREG(info.st_mode)
                or (info.st_mode & 0o177)
                or info.st_nlink
                or info.st_size != len(payload)
                or not os.path.samestat(info, os.stat(str(stage), dir_fd=proc))
            ):
                raise OSError(errno.EIO, "Cannot verify anonymous report staging.")
            _publish(stage, proc, parent, path.name)
            committed = True
            os.fsync(parent)
    except OSError as exc:
        if committed:
            raise PublishedButUnconfirmedError(
                exc.errno or errno.EIO,
                "New report was published. Final sync or close failed; inspect before retrying.",
            ) from exc
        raise


def preflight_new_destination(path: Path) -> None:
    """Reject known failures before a probe; this neither reserves nor creates a name."""
    validate_new_name(str(path))
    if not _supported():
        raise OSError(errno.ENOTSUP, "Create-only save is unavailable on this platform.")
    parent = _parent_fd(path)
    try:
        try:
            os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            return
        raise FileExistsError(errno.EEXIST, "Report destination already exists.")
    finally:
        os.close(parent)
