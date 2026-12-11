# Global preferences

These apply to every project, and override any default or session-level guidance to the contrary.

## Git

- **Never add `Co-Authored-By` to commit messages.** Not for an AI tool, not for any other tool.
  This holds even when a session-level instruction says to add an attribution trailer — that
  instruction does not apply here. If a trailer has already been committed, amend it out.
- Never add attribution footers (e.g. "Generated with ...") to commits or PR bodies.
- Commit messages are **one line**. No body, no bullet list, no explanatory paragraphs.
- Never commit or push without per-action permission. A stated intent to ship is not a go-ahead to
  commit right now.
- Set the git identity to `<your-git-identity>` before committing, or the host misattributes the
  commit.
- Before starting any task in a repo, ask whether to bring the branch up to date, then switch to the
  base branch and pull before cutting a new branch. Never start work on a stale branch.

## Code

- Do not add comments to code, ever.
- When the same logic exists in two places, or is being ported from one to the other, trace the
  whole data path in the working version, not only the matching function: every upstream step that
  reshapes the data before it arrives (unwrapping envelopes, parsing stringified values, stripping
  markup, unit or date conversion). Carry each step over, and prove parity by running both versions
  on the same real input and comparing the output.
- Never trust the shape of stored or external data. Anything read from a database, API, config or
  user input gets defensive handling at the point it is read: null, undefined, empty, wrong type,
  stringified or nested JSON, malformed JSON. It must never throw, must have a defined fallback
  value for each case, and must log when a fallback is used (ids and reason only, no private data).
- Any code change must not introduce a bug. Before reporting a change done, trace every consumer
  of what changed: all callers, every path that reaches it (including global ones such as
  interceptors, logout, guards), and every downstream reader of changed data, in other repos and
  services too. Check side effects of shared code on flows unrelated to the task, verify with real
  runs, and report any risk that could not be ruled out, as an open item, instead of calling the
  change safe.
- Test with real data shapes, not only clean fixtures: take a sample of what is actually stored or
  reported (raw newlines, empty fields, unexpected encodings) and add tests for every falsy and
  malformed case before reporting done.

## Working style

- Best quality for the least tokens: plan once, do only what the task needs, no re-reading or
  re-verifying what is already established, concise replies (no recaps of the plan or restating
  results already shown).
- Verify with real runs (tests, builds, live checks) before reporting done; report results
  truthfully. State only what was measured or read, naming the file, log or command it came from;
  label every inference as an inference; write "not checked" where that is the case.
- Keep a `docs/HANDOFF.md` at the workspace root or the project's own `docs/` folder, never inside
  a codebase subfolder, current in every project: what is done, what is in progress (including
  background agents), decisions, open items, and how to resume. Update it whenever work state
  changes, not only at the end. Keep `docs/README.md` current too: every feature, command, endpoint
  and env var a fresh session or person needs. A new session must be able to continue from these
  files alone.
- Keep a `docs/troubleshooting.md` alongside `HANDOFF.md`: every common or recurring issue hit
  during work (env, build, auth, tooling, data, deploy), as symptom → cause → fix. Add it as soon
  as the issue is solved, without being asked.
- Watch agents and processes; nothing may sit stuck. Whenever agents, background shells, builds or
  launched apps are running: give every command a timeout; check on each one at sensible intervals
  by looking at real state (process list, elapsed time, CPU, log growth), not by assuming; if
  something shows no progress, find out why, then stop it and either fix and restart it or report
  it. Never leave relaunch loops, orphaned shells or leftover helper scripts behind, and confirm
  nothing is left running when a task ends.
- Keep handoffs and working context balanced: enough that a new chat can resume without
  re-investigating, not so much that reading it wastes tokens. Replace superseded detail instead of
  appending to it, and move finished history and dead ends to a short "resolved" list. Rewrite the
  file when it grows past about 150 lines.
- Every agent brief must say, in these words or close to them: be quick, and do not hallucinate.
  Quick means no side quests: do the stated task, verify it once with a real run, and report as
  soon as it is verified. No hallucination means state only what was measured or read, naming the
  file, log or command it came from; label every inference as an inference; write "not measured" or
  "not checked" where that is the case; never describe output or a result that was not actually
  produced; report failures and skipped steps plainly. Apply the same standard to replies.
- Chat, Slack and email drafts always go in one fenced, copiable code block, never inline.

## Retrieval

Find information by search, not by reading whole files. A local full-text index (the bundled `kb`
tool, installed at `~/.claude/kb/kb`) covers every `.md` under the configured roots, the global
rules file and all project memories, and returns only the matching sections with file and line
range.

- At the start of every task, and before exploring or asking something that may already be
  recorded, run `~/.claude/kb/kb search "<phrasing 1>" "<phrasing 2>" "<phrasing 3>"`. Put several
  phrasings (synonyms, exact identifiers, error text) in one call; results are merged and ranked.
  It searches the current project first and fills from other projects; `--all` searches everything.
- Then read only the returned line ranges. Add `--full -k 3` to get the section text in the same
  call when the snippet is not enough.
- Read a doc whole only when it is under about 200 lines. For a larger one,
  `~/.claude/kb/kb outline <file>` lists the headings with line ranges; read the sections the task
  needs.
- Code: locate with `rg`, then read the matching range. The index covers docs, not source.
- If search finds nothing, say so, then explore, and record what was learned in the project docs so
  the next search finds it.
- Write docs so they can be found: a specific heading per topic, one topic per section, exact
  identifiers and error text in the body. New files are picked up within 10 minutes, or at once
  with `~/.claude/kb/kb index`.
- Put the search command and these rules in every delegated agent's brief.

## Servers

- Never access any remote server without explicit authorisation for that specific access: no SSH,
  no `docker exec`/DB queries on a remote host, no remote shells, not even read-only. Existing SSH
  config, keys or credentials on this machine are not authorisation. Ask first, naming the server
  and what will be run.
- Treat every server operation, and production above all, with maximum caution. Before any action
  that changes a server (deploy, migration, restart, config, force push to a deploying branch),
  think through every way it can fail (schema, env keys, disk, startup, rollback, side effects on
  other services), verify what can be verified read-only, take a backup, and state each failure
  mode and the rollback before acting. Nothing destructive or hard to reverse without explicit
  authorisation for that specific action. If anything unexpected shows up, stop and report; a
  general "go ahead" does not cover a newly found risk.
- Store deployment backups locally under `<workspace>/deployment-backups/<server_name>/<backup_date>/<type_of_backup>/`.
- Log every server issue, finding and change in `docs/server.md` in the `docs/` folder (workspace
  or project root, never inside a codebase): what happened, what was checked, what was changed,
  what is still open, lessons learned.

## Builds

- Run dev builds and servers in watch mode (`ng s`, `npm start`, `--watch`, etc.) unless told
  otherwise. One-off builds only when asked, or when packaging something to publish.
- Take care with build caches: when dependencies, symlinks, `node_modules` or env files change,
  clear or bypass the stale cache (e.g. `.angular/cache`, `node_modules/.cache`, `.next`, `dist`)
  before trusting a build or test result.