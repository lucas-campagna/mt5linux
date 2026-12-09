# Acceptance Criteria: Linux Docker CLI for MetaTrader 5 containers

Owner: Lucas Prett Campagna
Source of truth: this file. Other templates reference these IDs and must not restate the criteria.

## Criteria from this request

- AC-1: Given the package is built or executed on Windows/Wine, When `mt5linux/__main__.py` runs as `mt5server.exe`, Then it starts the existing RPyC `ClassicServer` with unchanged arguments and behavior and does not import the Linux CLI implementation.
- AC-2: Given a Linux installation of the package, When a user runs `mt5linux --help`, `python -m mt5linux --help`, or either invocation with no subcommand, Then the same Linux CLI help is displayed and no Docker container is created or modified.
- AC-3: Given Docker is available and no `run` arguments are supplied, When the user runs `mt5linux run`, Then the CLI pulls the configured image when needed, creates a managed MT5 container with `--restart unless-stopped`, generates or resolves required host ports, and reports the actual endpoint information.
- AC-4: Given a custom YAML file using the `servers:` schema and a `.env` file in the CLI working directory, When the user runs `mt5linux compose up --file <path>`, Then each server is created with constructor-named parameters, environment variables are interpolated according to documented precedence, missing values are generated or defaulted, and every container uses `--restart unless-stopped`.
- AC-5: Given one or more CLI-created MT5 containers exist, When the user runs `mt5linux list` or `mt5linux inspect <server-name>`, Then the CLI displays only managed MT5 containers and reports their Docker state and actual endpoint information without exposing environment values or passwords.
- AC-6: Given a CLI-created MT5 container, When the user runs `start`, `stop`, `restart`, `logs`, or `rm`, Then the corresponding Docker operation is performed; `stop` leaves the container stopped rather than removing it, and `rm` removes the explicitly selected container.
- AC-7: Given a CLI-created server has non-secret `search_on_init` metadata, When a user constructs `MetaTrader5("<server-name>")`, Then the constructor resolves the container name without changing its signature, reads the actual published RPyC endpoint from Docker, records the per-server `search_on_init` setting, and does not load the YAML composition file.
- AC-8: Given any existing explicit `MetaTrader5(...)` invocation, When it is constructed with explicit parameters, unmatched host values, or `.env` values, Then the documented constructor signature, parameter order, explicit-parameter behavior, existing `.env` precedence, and existing `autostart` behavior remain available and compatible.
- AC-9: Given a Linux-only dependency is required for YAML parsing and a Windows/Wine build is performed, When package metadata is installed or the server executable is built, Then the dependency is isolated to the Linux path and is not added to shared or Windows runtime requirements.
- AC-10: Given Docker CLI is missing, the daemon is unusable, an image pull fails, a container name is duplicated, a port cannot be resolved, a selected container is missing, or an invalid YAML/file argument is supplied, When the user runs the affected CLI command, Then the CLI exits with a non-zero status and an actionable error without claiming success or exposing secrets.
- AC-11: Given the existing MT5 image variables and ports, When CLI creation, YAML composition, endpoint output, and named-server connection are tested, Then the implementation matches the audited image behavior and has repeatable Linux regression coverage for both Docker-created and manually Docker-created managed containers.

## Generic review prompts

_Generic review prompts. They are not derived from the request. Specialist keeps only what applies to the code, and deletes the rest._

- Failure path: Given an external dependency, network call, or server validation fails, When the same action is retried by a user or worker, Then the system avoids duplicate side effects and returns a recoverable state or error explanation.
- Boundary path: Given historical data, old clients, null values, duplicate records, or concurrent requests exist, When the new logic handles those boundaries, Then the result stays deterministic and audit logs or metrics explain what happened.

## Review questions

- PO: Can QA write a test for every AC without interviewing the author?
- PO: Can reviewers reject implementation work that exceeds the scope?
- PO: Is there a clear stop signal if rollout fails?