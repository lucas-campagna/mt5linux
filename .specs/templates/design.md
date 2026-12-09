# Design: {feature name}
cce
Owner: Specialist
Reviewer: PO (scope and non-goals only)

## Context

- Stack/repo area: {name the repo area, module, or stack}
- Users/reviewers: {name the affected roles or reviewers}

## Goals

- Keep implementation aligned with the AC IDs in `acceptance-criteria.md`.
- Bring boundaries, failure paths, compatibility, and evidence into review before coding.
- Support small implementation slices instead of opportunistic adjacent refactors.

## Acceptance criteria mapping

Reference only, do not restate. For each AC, name the code area that satisfies it.

- AC-1: {module, file, or component}
- AC-2: {module, file, or component}

## Non-goals

- {copy from `spec.md`, do not change without PO approval}

## Decisions

1. Implement the smallest path that satisfies AC-1 first, then cover failure and boundary paths.
2. Every new behavior must map back to one AC ID.
3. Every high-risk path must leave proof in `evidence.md`.

## Constraints

- {list technical constraints, copied or linked from `spec.md`}

## Risks and trade-offs

- {list technical failure paths or migration risks}

## Rollout and rollback

- Rollout: behind a feature flag or staged release when possible.
- Watch: {list rollout metrics or rollback signals, as agreed with PO in `spec.md`}
- Rollback: {name the rollback step: flag off, revert, or migration reversal}
