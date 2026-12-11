# Changelog

## Unreleased

- Repo and package unified under the name `zagent-setup-kit`.
- Optional browser-testing MCP config (`templates/mcp/browser-testing.json`) using
  Playwright MCP, plus `docs/browser-testing.md` with install, customisation and security notes.
- Documented logged-in-profile options: `--user-data-dir` persistent profile and the
  Playwright Extension route (`--extension`, `--profile-dir-name`).
- Workspace-level `.vscode/mcp.json` so VS Code Copilot picks up the playwright server
  automatically when the repo folder is open.

## 0.1.0

- Initial release.
- Installer CLI (`zagent-setup-kit`) with `install` (dry-run default, `--apply` to write,
  timestamped backup, skip-if-exists policy, sha256 install record), `uninstall` and `status`.
- Generic global rules template (`templates/CLAUDE.md`).
- Ten generic workflow rules (`templates/rules/`).
- ECC-derived skills: config-gc, agent-self-evaluation, verification-loop, search-first,
  mcp-dependency-review, agent-security-hardening.
- Agents: opensource-sanitizer, opensource-forker.
- `kb`: full-text FTS5 search over Markdown docs, with tests.