# State 2 — Tool library rules and decisions

## Accepted decision A1 — A tool has one holder

### Normative rules

1. A tool with a loan that is not returned cannot be lent; the refusal names the holder.
2. Two attempts to lend one tool at once give one loan and one refusal.

### Formal invariants

- INV-01: at most one loan of a tool is not returned.

### Required tests

- INV-01: after two simultaneous attempts to lend one tool, one loan exists and one attempt was refused.

### Consequence

The owner takes a tool back before lending it again.

### Security review

Security review: PERFORMED

- authentication_credential_abuse: NOT_APPLICABLE; references: A1; rationale: one user on one computer; affected: A1
- secrets: NOT_APPLICABLE; references: A1; rationale: no secret is held; affected: A1
- authorization: APPLICABLE; references: A1; rationale: only the owner lends; affected: A1
- injection_interpreted_input: APPLICABLE; references: A1; rationale: a name is stored as data and never interpreted; affected: A1
- external_callbacks_webhooks: NOT_APPLICABLE; references: A1; rationale: none exist; affected: A1
- browser_boundary: NOT_APPLICABLE; references: A1; rationale: no browser; affected: A1
- files_artifacts: NOT_APPLICABLE; references: A1; rationale: no file is accepted; affected: A1
- concurrency: APPLICABLE; references: A1; rationale: rule 2; affected: A1
- dependencies: NOT_APPLICABLE; references: A1; rationale: no external service; affected: A1
