---
name: safe-release-qa
description: Standardize pre-push release checks: verify compiled release artifacts actually launch without crashing, confirm real build IDs and commit ancestry, and never claim shipped from build exit codes alone.
---

# Safe Release & Launch QA

A green debug build or `exit 0` archive step does not prove a release binary launches cleanly under release optimizations (`-O` / minified / bundled).

## Checklist Before Claiming Shipped

1. **Run the deterministic verify gate** (`make verify`) on the exact commit being released.
2. **Test the actual Release artifact** (optimized binary, production bundle, or container image):
   - Boot/launch it cleanly and verify zero crashes/fatal errors for a bounded smoke window.
   - Exercise the primary happy path (startup, auth/config load, health endpoint or initial screen).
3. **Verify live deployment state:**
   - Record the exact **git commit SHA**, **build/version number**, and **observed runtime status** (health check response, running PID/container digest, or store processing ID).
   - Never guess or reuse previous build numbers.
4. **Report untested surfaces honestly:** If hardware, external staging, or an integration environment was unavailable, state explicitly what was verified vs. unverified.
