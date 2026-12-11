# zagent-setup-kit

A generic, public agent setup kit for Claude Code, VS Code Copilot, Cursor and any MCP-capable
agent: a global rules template, a set of workflow rules,
ECC-derived skills, two open-source hygiene agents, a full-text Markdown search tool (`kb`),
optional browser testing via Playwright MCP, and an installer CLI. Zero runtime dependencies;
Node >= 18 and Python 3 (for `kb` only).

Works with: **Claude Code** · **VS Code Copilot** · **Cursor** · **Windsurf** · any MCP client.

## Quick start

Dry-run first (this is the default — nothing is written):

```
npx zagent-setup-kit install
```

Then apply:

```
npx zagent-setup-kit install --apply
```

The installer targets `~/.claude` by default (`--target <dir>` to change). Before writing it
creates a timestamped tar.gz backup under `~/.claude-backups/`. Existing files that differ are
skipped and reported; use `--force` to overwrite. Everything installed is recorded with sha256
hashes in `<target>/.zagent-kit-install.json`.

## Uninstall and status

```
npx zagent-setup-kit uninstall   # deletes exactly the recorded, unmodified files
npx zagent-setup-kit status      # shows the install record and drift
```

`uninstall` leaves user-modified files alone and reports them.

## What's in the kit

- **templates/CLAUDE.md** — a generic global-rules template (Git, Code, Working style,
  Retrieval, Servers, Builds). Installed only if no `CLAUDE.md` exists (or with `--force`).
- **templates/rules/** — one file per rule: verify-dont-guess, no-code-comments,
  ask-before-killing-processes, report-risky-actions, server-ops-caution, handoff-docs,
  copiable-messages, fix-issues-systemically, commit-permission, docs-verify-from-source.
- **templates/skills/** — skills derived from ECC (see attribution below): config-gc,
  agent-self-evaluation, verification-loop, search-first, mcp-dependency-review,
  agent-security-hardening.
- **templates/agents/** — opensource-sanitizer and opensource-forker, for scrubbing and
  forking private repos into open-source ones.
- **kb/** — `kb` indexes Markdown docs into SQLite FTS5 and returns only matching sections
  with file path and line range. See `kb/README.md`.
- **templates/mcp/browser-testing.json** — optional MCP config that lets the agent drive a
  real browser (navigate, click, fill forms, screenshot) via Playwright MCP. See
  `docs/browser-testing.md`.

## Attribution

Skills in `templates/skills/` are derived from [ECC](https://github.com/affaan-m/ECC),
MIT licensed, © Affaan Mustafa. Their attribution lines are kept intact.

## License

MIT — see [LICENSE](LICENSE).