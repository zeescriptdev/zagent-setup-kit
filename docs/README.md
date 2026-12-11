# docs/README.md

Everything a fresh session needs.

## Layout

- `bin/cli.js` — installer CLI (plain Node, zero deps, Node >= 18).
- `templates/CLAUDE.md` — generic global rules template.
- `templates/rules/*.md` — one file per workflow rule (10 files).
- `templates/skills/` — ECC-derived skills (config-gc, agent-self-evaluation,
  verification-loop, search-first, mcp-dependency-review, agent-security-hardening).
- `templates/agents/` — opensource-sanitizer.md, opensource-forker.md.
- `kb/kb` — Markdown full-text search tool (Python 3 stdlib, SQLite FTS5).
- `kb/test_kb.py` — its test suite.
- `kb/README.md` — kb usage and config keys.
- `package.json` — npm package `zagent-setup-kit`, bin `zagent-setup-kit`.

## Commands

```
node --check bin/cli.js                  # syntax-check the CLI
node bin/cli.js --help                   # CLI help
node bin/cli.js install                  # dry-run against ~/.claude
node bin/cli.js install --apply          # write (backs up first)
node bin/cli.js status                   # install record + drift
node bin/cli.js uninstall                # remove recorded, unmodified files
cd kb && python3 -m unittest -v          # kb tests (65 tests, temp dirs only)
npm test                                 # both of the above
```

## Env vars

- `KB_CONFIG` — path to kb config (default `~/.claude/kb/config.json`).
- `KB_DB` — path to the kb SQLite index (default `~/.claude/kb/index.sqlite`).

## Hard rules for this repo

- No code comments anywhere.
- No PII: run the PII scan (see `docs/troubleshooting.md`) before any commit or publish.
- Never commit, push, or publish without explicit per-action permission.