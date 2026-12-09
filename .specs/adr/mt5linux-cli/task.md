# Tasks: Linux Docker CLI for MetaTrader 5 containers

Owner: Specialist
Source of truth: `spec.md`, `acceptance-criteria.md`, `design.md`, `evidence.md`

## Review slices

- [x] [PO] Confirm scope, non-goals, and constraints in `spec.md`.
- [x] [Specialist] Add failing tests or executable examples for each AC ID.
- [x] [Specialist] Implement the smallest code path that satisfies AC-1: platform-isolated Linux CLI dispatch in `mt5linux/__main__.py`, preserving Windows/Wine `ClassicServer.run()`.
- [x] [Specialist] Implement Linux CLI parsing and both `mt5linux` and `python -m mt5linux` invocations for AC-2.
- [x] [Specialist] Implement direct `run` creation and Docker-only command construction for AC-3, including generated ports, `--restart unless-stopped`, image preparation, and endpoint reporting.
- [x] [Specialist] Implement the custom `servers:` YAML parser, `.env` interpolation, and `compose up/down` lifecycle for AC-4 and AC-6.
- [x] [Specialist] Implement managed-container discovery, `list`, `inspect`, lifecycle commands, and secret-safe output for AC-5 and AC-6.
- [x] [Specialist] Implement non-secret `search_on_init` metadata and backward-compatible `MetaTrader5("<server-name>")` Docker lookup for AC-7 and AC-8.
- [x] [Specialist] Add Linux-only dependency isolation, console-script metadata, and Windows dependency checks for AC-9.
- [x] [Specialist] Add failure-path handling and deterministic errors for known risks in AC-10: missing/unusable Docker, pull failures, duplicate names, missing containers, unresolved endpoints, invalid YAML/file arguments, and secret suppression.
- [x] [Specialist] Audit current image variables/ports and add Linux repeatable regression coverage for AC-11.
- [x] [Specialist] Attach test output, Windows server smoke-test notes, CLI transcripts, and manual QA notes to `evidence.md`.

## Acceptance criteria to satisfy

- [x] AC-1: Windows/Wine server remains unchanged.
- [x] AC-2: Both Linux CLI invocation forms work.
- [x] AC-3: `run` creates a default managed container.
- [x] AC-4: YAML `compose up` interpolates and starts servers.
- [x] AC-5: Managed containers can be listed and inspected safely.
- [x] AC-6: Lifecycle commands operate on selected containers.
- [x] AC-7: Python constructor resolves a server name and metadata.
- [x] AC-8: Existing explicit constructor behavior remains compatible.
- [x] AC-9: Linux-only dependencies are isolated.
- [x] AC-10: Docker, configuration, and boundary failures are actionable.
- [x] AC-11: Image behavior and repeatable regression coverage match requirements.

## Suggested implementation order

1. Contract and state model
2. Read path or display behavior
3. Write path or mutation behavior
4. Failure handling and rollback hooks
5. Tests, observability, and review evidence

## AI coding prompt

Use `spec.md`, `acceptance-criteria.md`, `design.md`, and `evidence.md` as the source of truth. Implement only the listed tasks. After coding, produce a diff summary that maps every changed file to a task and an AC ID, and list the evidence items you attached.