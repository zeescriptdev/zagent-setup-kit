# Server operations caution

Treat every remote server operation with maximum caution.

- Never access a remote server without explicit authorisation for that specific access, even
  read-only. Existing SSH config, keys or credentials are not authorisation.
- Before any change (deploy, migration, restart, config, force push to a deploying branch):
  do a full failure analysis (schema, env keys, disk, startup, rollback, side effects on other
  services), run every read-only check that can be run, take a backup, and get explicit
  per-action authorisation.
- If anything unexpected shows up mid-operation, stop and report. A general "go ahead" does not
  cover a newly found risk.
- Log every server issue, finding and change in `docs/server.md`.