# Create a new local report without replacing evidence

From Python, call `netscope.cli.save_new_report(data, filename, as_json=False,
*, save_format=None)`. The payload and format-selection rules are identical to
`save_report`. Use a **new name**: a file, directory, FIFO, or any symlink already
occupying that name is never overwritten, and any concurrent creator wins or
loses atomically. The existing CLI flags and `save_report` behavior have not changed.

The implementation currently supports Linux with a trusted mounted procfs,
anonymous temporary files, hard links, and directory fsync on the destination
filesystem. It refuses symlinked parent components and parent traversal (`..`).
Use an ordinary owner-controlled directory. The operation pins its directory
while writing; renaming or unlinking that directory externally can change where
the result is reachable. Filesystem/kernel and storage durability guarantees
are required; this does not defend against a hostile same-user process that can
modify the report or mount namespace, a privileged adversary, or a broken filesystem.

Bytes are written using a private anonymous inode in the destination directory.
The writer must finish, sync, and close successfully before the name is
published atomically. New permissions are 0600 or stricter under the user's
umask. On a pre-publication error no partial filename or temporary path is
left. Unsupported systems fail rather than silently use overwrite semantics.
If the name already exists, use another destination; never unlink it simply
to make a retry succeed. If `PublishedButUnconfirmedError` from
`netscope.report_publication` is raised, the name was already published, but
the final sync or cleanup failed. Inspect the destination; do not retry blindly.
A process interruption during the commit can likewise have an uncertain outcome.

## Opt-in command line

Run `python -m netscope dns HOST --json --output-new PATH` with an explicitly
chosen new destination. The option must be spelled in full after a diagnostic
subcommand; it is mutually exclusive with `--output`. The preflight rejects
an occupied path before diagnostics but does not reserve the name, space, or
filesystem support; a concurrent creator can still win later. Stdout may
already contain the requested diagnostic report if saving fails. Inspect an
uncertain post-publication result rather than retrying or deleting an existing
name. The ordinary `--output` contract is unchanged.
