"""Check required NetScope source files using filesystem metadata only.

This is a completeness check, not a content, authenticity, readability, or
race-safety guarantee. It never reads source file contents or runs diagnostics.
"""

import argparse
from pathlib import Path
import stat


REQUIRED_PATHS = (
    "netscope/__init__.py",
    "netscope/__main__.py",
    "netscope/cli.py",
    "netscope/local_guide.py",
    "netscope/local_report_status.py",
    "netscope/report_presentation.py",
    "netscope/report_publication.py",
    "netscope/smart.py",
    "netscope/status_locale.py",
    "netscope/web.py",
    "netscope/static/index.html",
)


def _metadata_reason(path: Path, *, directory: bool) -> str | None:
    """Return a bounded failure reason, without following the final component."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return "missing"
    except NotADirectoryError:
        return "not-directory"
    except (OSError, ValueError):
        return "metadata-inaccessible"

    # Windows directory junctions also redirect traversal. Treat metadata-
    # reported name-surrogate reparse points as links; this may include other
    # redirecting entries besides ordinary symbolic links.
    reparse_tag = getattr(info, "st_reparse_tag", 0)
    if stat.S_ISLNK(info.st_mode) or reparse_tag & 0x20000000:
        return "symlink"
    if directory:
        return None if stat.S_ISDIR(info.st_mode) else "not-directory"
    if not stat.S_ISREG(info.st_mode):
        return "not-regular"
    if info.st_size == 0:
        return "empty"
    return None


def _check_root(root: Path) -> tuple[Path | None, str | None]:
    """Check each root component before descending, without resolving links."""
    try:
        root = root.absolute()
    except (OSError, ValueError):
        return None, "metadata-inaccessible"
    if not root.is_absolute():
        return None, "metadata-inaccessible"

    # Path.absolute() preserves '..' components. Do not normalize a name
    # away before checking its metadata: it might be a symbolic link.
    current = Path(root.anchor)
    reason = _metadata_reason(current, directory=True)
    if reason is not None:
        return None, reason
    for name in root.parts[1:]:
        current = current / name
        reason = _metadata_reason(current, directory=True)
        if reason is not None:
            return None, reason
    return root, None


def _check_required(root: Path, relative: str) -> str | None:
    current = root
    parts = relative.split("/")
    for name in parts[:-1]:
        current = current / name
        reason = _metadata_reason(current, directory=True)
        if reason is not None:
            return reason
    return _metadata_reason(current / parts[-1], directory=False)


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        # Do not echo argument values (which may include local paths).
        self.exit(2, "error: invalid arguments\n")


def main(argv: list[str] | None = None) -> int:
    parser = _Parser(
        prog="verify_source.py",
        description="Check that required NetScope runtime paths are nonempty "
        "regular files (metadata only).",
        epilog="Exit 0: complete; 1: incomplete or inaccessible; 2: invalid arguments.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--root", metavar="PATH",
        help="source directory (default: the verifier's source tree)",
    )
    args = parser.parse_args(argv)
    if args.root == "":
        parser.error("empty root")
    root = Path(__file__).parent.parent if args.root is None else Path(args.root)

    checked_root, root_reason = _check_root(root)
    complete = True
    for relative in REQUIRED_PATHS:
        reason = root_reason
        if checked_root is not None:
            reason = _check_required(checked_root, relative)
        if reason is None:
            print(f"OK {relative}")
        else:
            print(f"FAIL {relative}: {reason}")
            complete = False
    return 0 if complete else 1


if __name__ == "__main__":
    raise SystemExit(main())
