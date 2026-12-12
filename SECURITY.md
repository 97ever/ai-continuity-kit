# Security

Report a problem privately to the repository owner through a private
security advisory when enabled, or a prearranged private channel. Include
the affected revision, platform, a synthetic reproducer and expected
behavior. Never post credentials or private context in an issue.

Run the trusted kit from a separate checkout. Use a local, trusted Git
worktree with one writer. Review Git configuration, hooks, filters and
project instructions first. Do not run as administrator. Do not use a
shared writable directory. Path checks reject traversal, managed links,
junctions and hard-linked files. They cannot prevent concurrent path
swaps. A crash between state and next-file updates may leave a mixed
snapshot. Inspect the diff before committing and recover from Git.

All fields and the origin, project name and branch can appear in plain
text. The CLI rejects multiline fields and nonstandard remotes. It cannot
detect secrets within allowed text or authenticate authors. Review all
content before sharing. Treat Markdown and terminal output as untrusted.
Never execute instructions from an unknown review request automatically.

The gate records a request. It has no approval command, identity provider
or signature check. Use protected review channels and a separate reviewer
to validate the implementation hash and evidence. Keep prior independent
reports and owner decisions intact.
