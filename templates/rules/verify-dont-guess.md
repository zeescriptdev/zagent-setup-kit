# Verify, don't guess

When debugging a live bug, get runtime evidence before proposing a fix: logs, a reproduction, the
actual failing request or state. Never present a code-reading theory as a diagnosis.

- Reproduce the failure first, or state plainly that you could not.
- Read the real logs and the real data involved, not just the source that "looks wrong".
- A hypothesis is fine to state, but label it a hypothesis until evidence confirms it.
- Only after evidence points at a cause, propose the fix, and verify the fix against the same
  evidence.