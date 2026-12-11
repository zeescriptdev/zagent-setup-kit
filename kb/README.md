# kb — local Markdown full-text search

`kb` indexes Markdown docs into a SQLite FTS5 database and returns only the
matching sections with file path and line range, so an agent never has to read
whole files. Python 3 standard library only, no network access.

## Commands

```
kb search "query one" "query two"      top 6 sections, merged and ranked
kb search "term" -k 4                  change result count (1-50)
kb search "term" --full                whole section body instead of a snippet
kb search "term" --all                 search every project, no scoping
kb search "term" --scope <dir>         scope by path instead of current directory
kb outline <file> --depth 3            heading tree with line ranges
kb index                               force a full scan
kb index --rebuild                     delete the database and rebuild
kb status                              paths, counts, last full scan
```

Result lines look like `[n] path:start-end  Heading  (mtime)` followed by a
snippet. Read a range with `sed -n 'START,ENDp' FILE`. Put `--` before a query
that starts with a dash.

## Config

Config file: `~/.claude/kb/config.json` (override with env `KB_CONFIG`).
A missing or malformed config falls back to built-in defaults with one line on
stderr.

- `roots`: directories walked for docs; the first-level directory under a root
  is a project
- `extra_files`: always indexed, project `global`
- `memory_glob`: memory files, mapped to the project whose encoded path is the
  longest match, else `global`
- `extensions`, `exclude_dirs`, `max_file_bytes`: what to walk and skip
- `chunk_chars`: sections longer than this are split at blank lines
- `full_scan_hours`, `scope_scan_minutes`: rescan cadence

Index location: `~/.claude/kb/index.sqlite` (override with env `KB_DB`; the
name must end in `.sqlite` or `.db`).

## Tests

```
cd kb && python3 -m unittest -v
```

Tests use temp directories only and never touch a real index.