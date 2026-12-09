# Acceptance Criteria: {feature name}

Owner: PO
Source of truth: this file. Other templates reference these IDs and must not restate the criteria.

## Criteria from this request

Write each criterion as observable Given/When/Then. Keep IDs stable once published.

- AC-1: Given {context}, When {action}, Then {observable result}
- AC-2: Given {context}, When {action}, Then {observable result}

## Generic review prompts

_Generic review prompts. They are not derived from the request. Specialist keeps only what applies to the code, and deletes the rest._

- Failure path: Given an external dependency, network call, or server validation fails, When the same action is retried by a user or worker, Then the system avoids duplicate side effects and returns a recoverable state or error explanation.
- Boundary path: Given historical data, old clients, null values, duplicate records, or concurrent requests exist, When the new logic handles those boundaries, Then the result stays deterministic and audit logs or metrics explain what happened.

## Review questions

- PO: Can QA write a test for every AC without interviewing the author?
- PO: Can reviewers reject implementation work that exceeds the scope?
- PO: Is there a clear stop signal if rollout fails?
