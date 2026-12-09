# Tasks: Linux Docker CLI for MetaTrader 5 containers

Owner: Specialist
Source of truth: `spec.md`, `acceptance-criteria.md`, `design.md`, `evidence.md`

## Review slices

- [ ] [PO] Confirm scope, non-goals, and constraints in `spec.md`.
- [ ] [Specialist] Add failing tests or executable examples for each AC ID.
- [ ] [Specialist] Implement the smallest code path that satisfies AC-1: platform-isolated Linux CLI dispatch in `mt5linux/__main__.py`, preserving Windows/Wine `ClassicServer.run()`.
- [ ] [Specialist] Implement Linux CLI parsing and both `mt5linux` and `python -m mt5linux` invocations for AC-2.
- [ ] [Specialist] Implement direct `run` creation and Docker-only command construction for AC-3, including generated ports, `--restart unless-stopped`, image preparation, and endpoint reporting.
- [ ] [Specialist] Implement the custom `servers:` YAML parser, `.env` interpolation, and `compose up/down` lifecycle for AC-4 and AC-6.
- [ ] [Specialist] Implement managed-container discovery, `list`, `inspect`, lifecycle commands, and secret-safe output for AC-5 and AC-6.
- [ ] [Specialist] Implement non-secret `search_on_init` metadata and backward-compatible `MetaTrader5("<server-name>")` Docker lookup for AC-7 and AC-8.
- [ ] [Specialist] Add Linux-only dependency isolation, console-script metadata, and Windows dependency checks for AC-9.
- [ ] [Specialist] Add failure-path handling and deterministic errors for known risks in AC-10: missing/unusable Docker, pull failures, duplicate names, missing containers, unresolved endpoints, invalid YAML/file arguments, and secret suppression.
- [ ] [Specialist] Audit current image variables/ports and add Linux repeatable regression coverage for AC-11.
- [ ] [Specialist] Attach test output, Windows server smoke-test notes, CLI transcripts, and manual QA notes to `evidence.md`.

## Acceptance criteria to satisfy

- [ ] AC-1: Windows/Wine server remains unchanged.
- [ ] AC-2: Both Linux CLI invocation forms work.
- [ ] AC-3: `run` creates a default managed container.
- [ ] AC-4: YAML `compose up` interpolates and starts servers.
- [ ] AC-5: Managed containers can be listed and inspected safely.
- [ ] AC-6: Lifecycle commands operate on selected containers.
- [ ] AC-7: Python constructor resolves a server name and metadata.
- [ ] AC-8: Existing explicit constructor behavior remains compatible.
- [ ] AC-9: Linux-only dependencies are isolated.
- [ ] AC-10: Docker, configuration, and boundary failures are actionable.
- [ ] AC-11: Image behavior and repeatable regression coverage match requirements.

## Suggested implementation order

1. Contract and state model
2. Read path or display behavior
3. Write path or mutation behavior
4. Failure handling and rollback hooks
5. Tests, observability, and review evidence

## AI coding prompt

Use `spec.md`, `acceptance-criteria.md`, `design.md`, and `evidence.md` as the source of truth. Implement only the listed tasks. After coding, produce a diff summary that maps every changed file to a task and an AC ID, and list the evidence items you attached.