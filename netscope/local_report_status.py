"""Read one explicitly selected, bounded local JSON report for status presentation."""

from __future__ import annotations

import json
import os
import stat
from typing import Any

from .report_presentation import status_only_report


MAX_LOCAL_REPORT_BYTES = 1024 * 1024


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Ambiguous JSON object.")
        result[key] = value
    return result


def _reject_constant(_value: str) -> Any:
    raise ValueError("Invalid JSON constant.")


def _unused_json_number(_token: str) -> None:
    # The JSON scanner has validated the number syntax. Status-only output
    # uses only an exact string status, never a numeric report field. Avoid
    # converting discarded numbers, including very long integer tokens, to
    # Python numeric objects; retain ordinary object/duplicate validation.
    return None


def status_from_local_report(filename: str) -> dict[str, str]:
    """Return only the fixed existing status and caveat, never file details."""
    # A pathname supplied by the user is the only input. Do not fetch URLs,
    # interpret network-share paths, expand the selection, or open symlinks.
    if not filename or "://" in filename or filename.startswith(("//", "\\\\")):
        raise ValueError("Choose a local report file.")

    before = os.lstat(filename)
    if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_LOCAL_REPORT_BYTES:
        raise ValueError("Choose a regular report file within the size limit.")

    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    # Where available, do not follow a link even if the path changed between
    # inspection and open; do not block on a replaced special file.
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(filename, flags)
    try:
        current = os.fstat(fd)
        if (
            not stat.S_ISREG(current.st_mode)
            or current.st_size > MAX_LOCAL_REPORT_BYTES
            or not os.path.samestat(before, current)
        ):
            raise ValueError("The selected report file changed.")
        with os.fdopen(fd, "rb", closefd=False) as source:
            raw = source.read(MAX_LOCAL_REPORT_BYTES + 1)
        # A writer can change the content in place even when the descriptor
        # still identifies the same regular file. Reject an observed change
        # in its size or modification metadata; this is not an atomic snapshot.
        after = os.fstat(fd)
        if (after.st_size != current.st_size
                or after.st_mtime_ns != current.st_mtime_ns
                or after.st_ctime_ns != current.st_ctime_ns):
            raise ValueError("The selected report file changed.")
    finally:
        os.close(fd)

    if len(raw) > MAX_LOCAL_REPORT_BYTES:
        raise ValueError("Report exceeds the size limit.")
    # Accept one optional leading UTF-8 BOM from an editor or redirected
    # stream; strict decoding, the byte limit and JSON checks still apply.
    try:
        report = json.loads(
            raw.decode("utf-8-sig"),
            object_pairs_hook=_unique_object,
            parse_int=_unused_json_number,
            parse_float=_unused_json_number,
            parse_constant=_reject_constant,
        )
    except (ValueError, RecursionError):
        raise ValueError("Invalid UTF-8 JSON report.") from None
    if not isinstance(report, dict):
        raise ValueError("A JSON report must be an object.")

    # The existing allowlist is the only status vocabulary. Do not derive a
    # status from any other content or expose the original report.
    return status_only_report(report)
