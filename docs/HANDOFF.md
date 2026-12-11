# HANDOFF

## Current state

- Repo is pre-first-commit: everything is staged-ready, nothing committed or pushed.
- GitHub owner and npm package name are fixed by the project spec (see package.json).

## What works

- `kb/`: copied from the local `~/.claude/kb/`, sanitized; `python3 -m unittest -v` in `kb/`
  passes (65 tests).
- `bin/cli.js`: zero-dependency installer with `install` (dry-run default, `--apply`),
  `uninstall`, `status`, `--version`, `--help`.
- Templates: generic `CLAUDE.md`, 10 rules, 6 ECC-derived skills, 2 agents; sanitized.
- Root `README.md`, `CHANGELOG.md`, `LICENSE` (MIT), `package.json`.

## Open items

- Replace `<your-name>` in LICENSE and `<your-git-identity>` / `<workspace>` placeholders where
  a real value is wanted before publishing.
- First commit, `gh repo create`, and `npm publish` are deliberately NOT done yet.
- `npm pack` dry run not checked.

## How to resume

1. `git status` — everything should be untracked/staged, no commits.
2. Run the checks in `docs/README.md` (kb tests, `node --check bin/cli.js`, PII scan).
3. Commit, create the repo, publish — each only with explicit per-action permission.