# Changelog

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