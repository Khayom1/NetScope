"""Presentation helpers for an already-completed ordinary diagnostic report."""

from typing import Any, Mapping


_STATUS_LABELS = {
    "healthy": "healthy",
    "limited": "limited",
    "problem": "problem",
}
_STATUS_NOTE = "Status only; not a full diagnostic report or a security assessment."


def status_only_report(report: Mapping[str, Any]) -> dict[str, str]:
    """Build a deliberately small, fixed-vocabulary report without private fields."""
    # Use only the existing summary status, never findings, addresses, check
    # values, errors or any other free text. An unrecognized status is not
    # interpreted or echoed: indicate that the summary is unavailable.
    status = report.get("status")
    label = _STATUS_LABELS.get(status, "unavailable") if type(status) is str else "unavailable"
    return {"status": label, "note": _STATUS_NOTE}
