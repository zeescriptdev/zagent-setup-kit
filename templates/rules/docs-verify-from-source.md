# Verify docs from source

Verify every claim in documentation against the actual source or config, never from naming
conventions or memory.

- Before writing that a command, flag, env var, endpoint or behaviour exists, open the file that
  defines it and read it.
- If it cannot be verified, write "not checked" instead of asserting it.
- When behaviour and docs disagree, fix the docs to match the source, or report the discrepancy —
  never paper over it.