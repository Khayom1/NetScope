"""Run the same CLI via `python -m netscope` as via `python -m netscope.cli`."""

from .cli import _run_cli


if __name__ == "__main__":
    _run_cli()
