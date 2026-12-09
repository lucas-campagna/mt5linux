# Test Evidence: {feature name}

Sections are marked **[PO]** or **[Specialist]**.

## Acceptance evidence [PO]

Each AC ID from `acceptance-criteria.md` needs one proof item below.

- [ ] AC-1: {proof: test name, screenshot, or log query}
- [ ] AC-2: {proof: test name, screenshot, or log query}

## Automated checks [Specialist]

_Generic review prompts. They are not derived from the request. Keep only what applies to the code._

- [ ] Unit tests for state rules and validators.
- [ ] Integration test for the happy path.
- [ ] Regression test for at least one failure path.
- [ ] Contract or snapshot test if the change affects API, schema, or UI state.

## Manual review [PO]

- [ ] Screenshot or screen recording for the primary user flow.
- [ ] Reviewer note mapping changed files to AC IDs.
- [ ] Confirmation that non-goals were not implemented.

## Release evidence [PO]

- {list rollout metrics or rollback signals}

## Stop or rollback signal [PO]

- Stop rollout if any release signal moves outside the expected range for two consecutive checks.
- Roll back with the step named in `design.md` [Specialist].

## Commands to attach [Specialist]

```bash
# Replace with real project commands
npm test
npm run lint
npm run test:e2e
```
