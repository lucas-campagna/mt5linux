# Tasks: {feature name}

Owner: Specialist
Source of truth: `spec.md`, `acceptance-criteria.md`, `design.md`, `evidence.md`

## Review slices

- [ ] [PO] Confirm scope, non-goals, and constraints in `spec.md`.
- [ ] [Specialist] Add a failing test or executable example for each AC ID.
- [ ] [Specialist] Implement the smallest code path that satisfies AC-1: {describe}
- [ ] [Specialist] Add failure-path handling for known risks: {list failure paths or migration risks}
- [ ] [Specialist] Add migration, rollout, or feature-flag handling if state changes.
- [ ] [Specialist] Attach test output, screenshots, log queries, or manual QA notes to `evidence.md`.

## Acceptance criteria to satisfy

- [ ] AC-1: {copy the ID and short title from `acceptance-criteria.md`}
- [ ] AC-2: {copy the ID and short title from `acceptance-criteria.md`}

## Suggested implementation order

1. Contract and state model
2. Read path or display behavior
3. Write path or mutation behavior
4. Failure handling and rollback hooks
5. Tests, observability, and review evidence

## AI coding prompt

Use `spec.md`, `acceptance-criteria.md`, `design.md`, and `evidence.md` as the source of truth. Implement only the listed tasks. After coding, produce a diff summary that maps every changed file to a task and an AC ID, and list the evidence items you attached.
