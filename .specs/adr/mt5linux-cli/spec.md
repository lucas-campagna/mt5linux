# Spec: Linux Docker CLI for MetaTrader 5 containers

Owner: Lucas Prett Campagna
Technical owner: Specialist
Status: Draft for review
Last updated: 2026-12-08

Sections are marked **[PO]** or **[Specialist]**. Each owner fills their own sections. Acceptance criteria are not restated here; they live in `acceptance-criteria.md` (IDs AC-1, AC-2, ...).

## Goal [PO]

Provide a Linux-only Docker CLI for managing MetaTrader 5 container instances. The CLI must support direct instance creation and declarative YAML composition without changing the Windows/Wine RPyC server entrypoint or adding a persistent control service. The first shippable scope includes instance creation, listing, Docker-like lifecycle commands, logs, custom `servers:` YAML composition, environment-variable interpolation, persistent restart behavior, and a backward-compatible Python server-name lookup for connection.

## Primary users [PO]

- Linux operators creating and operating multiple MetaTrader 5 instances.
- Python application authors connecting to instances by server name or explicit parameters.
- Windows/Wine users operating the unchanged standalone RPyC server.
- Maintainers and reviewers responsible for compatibility, dependencies, and release behavior.

## Repo context [Specialist]

- `mt5linux/__main__.py` currently invokes `rpyc.cli.rpyc_classic.ClassicServer.run()`. `.github/workflows/build-server.yml` packages this path as the Windows `mt5server.exe`.
- `mt5linux/metatrader5.py` defines `MetaTrader5.__init__`, resolves values from `.env` and defaults, and constructs `ContainerManager`.
- `mt5linux/_container_manager.py` and `mt5linux/_runtime.py` currently support automatic Docker/udocker selection. The new CLI is Docker-only and must not change this existing library path.
- `mt5linux/_base_runtime.py` and `mt5linux/_docker_runtime.py` build Docker commands and currently use `--rm`; `docker/src/*` defines the MT5, RPyC, Wine, Xvfb, VNC, and noVNC behavior.
- `pyproject.toml` currently has the shared Python dependencies and no console script. Linux dependency isolation and the `mt5linux` command must be added without changing Windows/Wine dependencies.

## Requirements

Covered by `acceptance-criteria.md`. Each AC must map to at least one task in `task.md`.

## Non-goals [PO]

- Do not add `--rm` or `--no-rm` flags or manage automatic container removal.
- Do not add udocker support, a long-running management server, a Docker API/SDK dependency, or an external orchestration service.
- Do not change `MetaTrader5.__init__`'s explicit signature or remove existing constructor arguments and `autostart` behavior.
- Do not implement `MetaTrader5` container creation from YAML or make the Python client load the composition file.
- Do not change `mt5server.exe`, its command arguments, dependencies, or release behavior.
- Do not manage arbitrary unrelated Docker containers under new CLI commands.

## Constraints

### Business constraints [PO]

- Existing Windows/Wine and explicit Python behavior must remain compatible.
- Credentials may be supplied only when a server is created; changing credentials on a running container is out of scope.
- The custom YAML format must use `servers:` with server names as keys and parameters named after `MetaTrader5.__init__` arguments.

### Technical constraints [Specialist]

- `__main__.py` is the Windows PyInstaller entrypoint. Linux dispatch must occur only on Linux and must preserve `ClassicServer.run()` in the existing Windows path.
- The new CLI uses only Docker commands. It must detect both CLI availability and daemon usability, and must not select udocker.
- New CLI-created containers use `--restart unless-stopped` and remain after `stop`; `rm` and `compose down` are explicit removal operations.
- The current image's constructor-like configuration includes host ports for RPyC, noVNC HTTP, and VNC. CLI lookup must resolve actual published host ports rather than assuming fixed ports.
- `search_on_init` is consumed by `MetaTrader5.initialize()`, while `timeout` and `materialized` are client-side settings. Because the Python client does not load the YAML, only `search_on_init` is stored by the CLI as non-secret Docker metadata for server-name lookup.
- If `MetaTrader5(host=...)` resolves a container name, Docker lookup takes precedence over the host interpretation. Existing non-container host values retain current behavior. Explicit `host=` remains the documented way to select a host when ambiguity is undesirable.
- The CLI reads `.env` from its current working directory and interpolates explicit `${VARIABLE}` references in YAML values. Unreferenced `.env` values are not implicitly assigned to fields; literal YAML values and documented defaults are used as written.
- The CLI must be usable as both `mt5linux ...` and `python -m mt5linux ...`.
- Linux-only dependencies must not be imported by the Windows server path or installed into shared runtime requirements.

## Risks

### Product risks [PO]

- A host value equal to a container name may resolve as the container rather than a hostname, as agreed.
- Users may expect credential changes after creation even though Docker environment values are creation-time settings.
- Generated ports may produce unexpected UI URLs if output does not clearly report actual endpoint mappings.
- Users may confuse removing containers with removing persistent terminal/account data stored only in the container filesystem.

### Technical risks [Specialist]

- Platform dispatch could accidentally alter the Windows server executable or import Linux-only code during PyInstaller analysis.
- Docker may be absent, unusable, or inaccessible through the current context; failures must be actionable and must not report partial success incorrectly.
- Existing library containers launched with `--rm` may disappear after exit. The new CLI must not attempt to manage removed instances as if they still exist.
- Published-port inspection may contain multiple mappings, unexpected IPv6 entries, or no mapped host port; parsing must remain deterministic.
- Secrets supplied through environment/YAML must not be exposed in list output, CLI help examples, logs generated by the CLI, or command diagnostics.
- The custom YAML parser dependency must remain Linux-only and must not alter Windows release dependencies.

## AI coding guardrails [Specialist]

- Implement only the scope listed in this spec.
- Map each code change to an AC ID or evidence item.
- Do not refactor unrelated modules unless the spec is updated first.
- Keep Windows/Wine behavior isolated from Linux CLI imports and dependency installation.
- Invoke Docker with argument arrays rather than shell strings, and avoid placing secret values in generated command diagnostics.
- Do not remove existing container-management behavior from `MetaTrader5` or `ContainerManager`; this spec does not authorize that migration.

## Open questions

- [PO] Who approves release?
- [PO] Which signal stops rollout or triggers rollback?
- [Specialist] Confirm whether the project's current image expects `NOVNC_PAGE_PORT`/`NOVNC_HOST` versus the Docker README's `VNC_PASSWORD` terminology before finalizing CLI flag names and documented defaults.
- [Specialist] Confirm whether a resolved container name should use Docker's host binding for client connection or preserve any explicitly supplied host string during lookup.

## Inputs still missing

- [PO] Release approval owner and rollback owner.
- [PO] Final decision on how `rm` and `compose down` communicate container-data deletion to users.
- [Specialist] Final image-variable audit for UI password and VNC/noVNC port behavior.
