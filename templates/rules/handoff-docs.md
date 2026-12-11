# Keep handoff docs current

Keep `docs/HANDOFF.md`, `docs/README.md` and `docs/troubleshooting.md` current as work happens,
not only at the end.

- `HANDOFF.md`: current state, what works, what is in progress, decisions, open items, how to
  resume. A fresh session must be able to continue from it alone.
- `README.md`: every feature, command, endpoint and env var a fresh session or person needs.
- `troubleshooting.md`: every recurring issue as symptom → cause → fix, added as soon as the issue
  is solved.
- Replace superseded detail instead of appending; rewrite a file when it grows past about 150
  lines.