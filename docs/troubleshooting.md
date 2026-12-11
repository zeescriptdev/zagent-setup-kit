# Troubleshooting

Symptom → cause → fix.

## npm pack / extract issues

- Symptom: `npm pack` or extracting the tarball fails or produces an incomplete tree.
  Cause: not checked in this repo yet (no pack run performed). Fix if hit: verify
  `package.json` `files` covers everything the CLI reads at runtime (`bin`, `templates`,
  `kb`), then `npm pack --dry-run` and inspect the listing before publishing.

## kb tests

- Run from inside the `kb/` directory: `cd kb && python3 -m unittest -v`. Tests create temp
  directories only and never touch a real index. From the repo root:
  `python3 -m unittest discover -s kb -v`.
- Symptom: `database is locked` during a kb run. Cause: another kb process holds the write
  lock. Fix: searches keep working from the last committed snapshot; retry `kb index` after
  the other run ends.

## Installer

- Symptom: `install` reports many `skip-differs`. Cause: the target already has files that
  differ from the templates. Fix: review, then re-run with `--force` if overwriting is intended.
- Symptom: `uninstall` says "No install record". Cause: nothing was installed with `--apply`,
  or the record was deleted. Fix: nothing to do.
- Backups land in `~/.claude-backups/claude-backup-<timestamp>.tar.gz`; restore with
  `tar -xzf <archive> -C <parent-of-target>`.

## PII scan

Run before every commit/publish, from the repo root:

```
grep -rniE "<PII-PATTERN-FILE>" --exclude-dir=.git .
```

The pattern file (kept outside the repo, e.g. `~/.pii-pattern`) lists the forbidden names, email, IP and key regexes; it is not committed. Expected hits are only `<your-email>`-style placeholders in LICENSE/README; fix anything else.