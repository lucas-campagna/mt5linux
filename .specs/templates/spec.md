# Spec: {feature name}

Owner: {PO name}
Technical owner: {specialist name}
Status: Draft for review
Last updated: {YYYY-MM-DD}

Sections are marked **[PO]** or **[Specialist]**. Each owner fills their own sections. Acceptance criteria are not restated here; they live in `acceptance-criteria.md` (IDs AC-1, AC-2, ...).

## Goal [PO]

{describe the request: current problem, expected behavior, first shippable scope}

## Primary users [PO]

- {name the affected roles or reviewers}

## Repo context [Specialist]

{name the repo area, module, or stack. Verify paths and module names against the code.}

## Requirements

Covered by `acceptance-criteria.md`. Each AC must map to at least one task in `task.md`.

## Non-goals [PO]

- {list what this change must not touch}

## Constraints

### Business constraints [PO]

- {list rollout timing, approval, or compliance constraints}

### Technical constraints [Specialist]

- {list compatibility, data, API, or schema constraints found in the code}

## Risks

### Product risks [PO]

- {list user-facing or business risks}

### Technical risks [Specialist]

- {list failure paths or migration risks found in the code}

## AI coding guardrails [Specialist]

- Implement only the scope listed in this spec.
- Map each code change to an AC ID or evidence item.
- Do not refactor unrelated modules unless the spec is updated first.

## Open questions

- [PO] Who approves release?
- [PO] Which signal stops rollout or triggers rollback?
- [Specialist] Any AC that is impossible or ambiguous given the code: list it here, do not change the AC silently.

## Inputs still missing

- [PO] Feature name that can work as an issue title.
- [PO] Concrete request: current problem, expected behavior, and first shippable scope.
- [PO] At least two observable, testable AC in `acceptance-criteria.md`.
- [PO] At least two affected roles or reviewers.
- [PO] At least two non-goals so reviewers can reject scope creep.
- [PO] At least two rollout metrics or rollback signals.
- [Specialist] Repo area, module, stack, or important dependencies.
- [Specialist] At least two technical constraints, such as compatibility, data retention, or API contracts.
- [Specialist] At least two technical failure paths or migration risks.
