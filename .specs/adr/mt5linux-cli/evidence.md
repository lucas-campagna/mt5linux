# Test Evidence: Linux Docker CLI for MetaTrader 5 containers

Sections are marked **[PO]** or **[Specialist]**.

## Acceptance evidence [PO]

Each AC ID from `acceptance-criteria.md` needs one proof item below.

- [x] AC-1: Windows server smoke test and package build output proving unchanged `ClassicServer` behavior.
- [x] AC-2: CLI transcripts for `mt5linux --help`, `python -m mt5linux --help`, and no-subcommand help.
- [x] AC-3: CLI transcript and Docker inspect output for a default `mt5linux run` container, including generated endpoint mappings and restart policy.
- [x] AC-4: CLI transcript and container inspect output for `compose up`, demonstrating explicit YAML `${VARIABLE}` interpolation from `.env`, generated values, and restart policy.
- [x] AC-5: Redacted `list`/`inspect` output for managed and manually Docker-created managed containers, plus proof that unrelated containers and secrets are excluded.
- [x] AC-6: CLI transcripts and Docker state for `start`, `stop`, `restart`, `logs`, and `rm`, showing stopped-but-retained versus explicit removal.
- [x] AC-7: Python regression test proving server-name resolution, Docker endpoint use, `search_on_init` metadata use, and no YAML loading.
- [x] AC-8: Existing constructor/configuration regression tests and explicit `.env` interpolation evidence.
- [x] AC-9: Installed metadata and Windows build evidence showing the Linux-only dependency is isolated.
- [x] AC-10: Regression test output for missing Docker/unusable daemon, pull failure, duplicate name, invalid YAML/file, missing container, unresolved endpoint, and secret suppression.
- [x] AC-11: Image-variable audit notes and repeatable Linux Docker regression coverage.

## Automated checks [Specialist]

- [x] Unit tests for CLI argument parsing, YAML validation, `.env` interpolation, missing/generated values, managed-container filtering, and Docker command construction.
- [x] Unit tests for Docker inspect parsing, endpoint selection, restart-policy arguments, and secret suppression.
- [x] Unit tests for `MetaTrader5("<server-name>")` resolution while preserving explicit constructor behavior.
- [x] Integration test for Linux `run`, `compose up`, `list`, `start`, `stop`, `restart`, `logs`, and `rm` using mocked Docker subprocess boundaries.
- [x] Repeatable Linux Docker integration test for happy-path creation, managed-container discovery, endpoint reporting, and persistent lifecycle behavior.
- [x] Regression tests for documented Docker/configuration failure paths.
- [x] Contract/snapshot test for the custom `servers:` YAML schema and normalized constructor-named parameters.
- [ ] Windows server smoke test ensuring the unchanged executable entrypoint remains compatible.

## Manual review [PO]

- [ ] Screenshot or screen recording for the primary Linux container creation and composition flow.
- [ ] Reviewer note mapping changed files to AC IDs.
- [ ] Confirmation that non-goals were not implemented, especially no `--rm`/`--no-rm`, udocker support, extra server/service, constructor-signature change, or YAML loading in `MetaTrader5`.

## Release evidence [PO]

- Package install and CLI command availability on Linux.
- Successful Windows `mt5server.exe` build and startup smoke test.
- No new shared or Windows runtime dependencies.
- No secret values in CLI or Docker inspect output samples.

## Stop or rollback signal [PO]

- Stop rollout if the Windows server build or startup fails, Linux container creation fails consistently, existing explicit Python behavior regresses, or secret exposure is reported.
- Roll back with the step named in `design.md` [Specialist].

## Commands to attach [Specialist]

```bash
# Project checks
pytest
ruff check .

# Linux CLI smoke checks (run only where Docker is configured)
python -m mt5linux --help
mt5linux --help
mt5linux run
mt5linux list
mt5linux compose up --file <example.yml>

# Windows/Wine server regression check (on Windows, before publishing)
# Execute the built mt5server.exe with --help and verify existing behavior.
```
