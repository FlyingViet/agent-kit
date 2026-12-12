## Goal

One concise sentence describing the user-facing or engineering outcome.

## Context

- Affected paths / modules: `path/to/file`
- Related commit / issue / error log: `<sha or log snippet>`
- Key decisions or trade-offs already made:

## Constraints

- Non-negotiable boundaries (backwards compatibility, zero prod mutations, file scope limits).

## Done When

- [ ] `make verify` passes with 0 failures and 0 secret-scan findings
- [ ] Focused unit/integration tests covering the new behavior pass (`<exact command>`)
- [ ] Release/smoke verification passes on `<target>` (record exact commit SHA and observed output)
