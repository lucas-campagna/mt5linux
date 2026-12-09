# Proposal: Linux Docker CLI for MetaTrader 5 containers

Owner: Lucas Prett Campagna
Status: Draft for review
Last updated: 2026-12-08

## Why

The current Linux Python package can connect to a standalone Wine server, attach to an existing server, or start a managed container through the library. Docker instances are managed inconsistently, there is no user-facing command-line interface for multiple instances, and the current package entrypoint is the Windows-oriented RPyC server binary.

The first shippable scope is a Linux-only, Docker-only CLI that creates and manages MetaTrader 5 container instances without introducing a persistent control service. Users must be able to create instances directly or declaratively with a custom `servers:` YAML file, inspect/manage them with Docker-like commands, and connect with a server name while preserving existing explicit Python constructor parameters.

## Who is affected

- Linux users who create and operate MetaTrader 5 container instances locally.
- Python application authors who connect using `MetaTrader5(...)`, including the proposed server-name shorthand.
- Windows/Wine users and operators of `mt5server.exe`, who must retain the existing server behavior.
- Maintainers and reviewers of the Docker runtime and release workflows.

## What changes

- Add Linux CLI subcommands for creating, listing, inspecting, starting, stopping, restarting, removing, and reading logs from MT5 containers.
- Add a declarative `compose up/down` flow using the project's custom `servers:` YAML schema and the `.env` file in the directory where the CLI is invoked.
- Support both the installed `mt5linux` command and `python -m mt5linux ...` on Linux.
- Extend the existing `MetaTrader5` constructor with server-name resolution through Docker lookup while keeping explicit parameters available.
- Record non-secret per-server settings needed by the Python client, including `search_on_init`, using Docker metadata so no separate configuration service or config-file lookup is introduced.

## Constraints to preserve

- The Windows/Wine server entrypoint and existing server arguments must not change.
- No dependency may be added to Windows/Wine dependencies; any Linux-only CLI dependency must be isolated to the Linux path.
- The CLI is a wrapper around the Docker CLI and Docker daemon; it must not run an additional server or management service.
- New containers must remain persistent with Docker's `--restart unless-stopped`; there are no `--rm` or `--no-rm` flags.
- Existing `MetaTrader5` constructor parameters and `autostart` behavior remain available during this transition.

## Impact

- Users/reviewers: Linux container operators, Python API users, Windows/Wine server operators, and maintainers.
- Stack/repo area: documented by the specialist in `spec.md`.
- Main risks: an existing positional host value colliding with a container name, Docker lookup/auth/daemon failures, leaked credential output, duplicate ports, and accidental regression of the Windows server executable.

## Review decision

- [ ] Scope approved
- [ ] Non-goals approved
- [ ] Evidence bar approved
- [ ] Rollback or stop signal approved