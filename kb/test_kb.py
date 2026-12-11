import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import hashlib
import shutil
import sqlite3
import subprocess
import tempfile
import threading
import unittest

KB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kb")
loader = importlib.machinery.SourceFileLoader("kb_module", KB_PATH)
spec = importlib.util.spec_from_loader("kb_module", loader)
kb = importlib.util.module_from_spec(spec)
loader.exec_module(kb)


def text_of(*lines):
    return "\n".join(lines) + "\n"


class KbCase(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="kbtest_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = os.path.join(self.tmp, "work")
        os.makedirs(self.root)
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        self.db = os.path.join(self.tmp, "index.sqlite")
        self.config_file = os.path.join(self.tmp, "config.json")
        self.config = {
            "roots": [self.root],
            "extra_files": [],
            "memory_glob": os.path.join(self.home, "projects", "*", "memory", "*.md"),
        }
        self.write_config()
        saved = {key: os.environ.get(key) for key in ("KB_DB", "KB_CONFIG")}
        os.environ["KB_DB"] = self.db
        os.environ["KB_CONFIG"] = self.config_file

        def restore():
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

        self.addCleanup(restore)

    def write_config(self, **overrides):
        self.config.update(overrides)
        with open(self.config_file, "w") as handle:
            json.dump(self.config, handle)

    def make_file(self, relative, content, raw=False, bump=0):
        path = os.path.join(self.root, relative)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb" if raw else "w", **({} if raw else {"encoding": "utf-8"})) as handle:
            handle.write(content)
        if bump:
            stamp = os.stat(path).st_mtime + bump
            os.utime(path, (stamp, stamp))
        return path

    def run_kb(self, *argv):
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = kb.main(list(argv))
            except SystemExit as exit_signal:
                code = exit_signal.code
        return code, out.getvalue(), err.getvalue()

    def search(self, *argv):
        return self.run_kb("search", *argv)


class ChunkingTests(unittest.TestCase):
    def test_headings_ranges_and_breadcrumbs(self):
        text = text_of("# Top", "intro", "## Sub", "sub body", "### Deep", "deep body", "## Next", "next body")
        chunks = kb.chunk_markdown(text, "f.md", 1500)
        summary = [(c[0], c[1], c[2]) for c in chunks]
        self.assertEqual(summary, [
            (1, 2, "Top"),
            (3, 4, "Top > Sub"),
            (5, 6, "Top > Sub > Deep"),
            (7, 8, "Top > Next"),
        ])
        self.assertEqual(chunks[1][3], "sub body")

    def test_hash_in_code_fence_ignored(self):
        text = text_of("# Real", "```bash", "# not a heading", "echo hi", "```", "after")
        chunks = kb.chunk_markdown(text, "f.md", 1500)
        self.assertEqual(len(chunks), 1)
        self.assertEqual((chunks[0][0], chunks[0][1]), (1, 6))
        self.assertIn("# not a heading", chunks[0][3])

    def test_tilde_fence_ignored(self):
        text = text_of("# Real", "~~~", "# inside", "~~~", "# After", "x")
        chunks = kb.chunk_markdown(text, "f.md", 1500)
        self.assertEqual([c[2] for c in chunks], ["Real", "After"])

    def test_oversized_section_split_with_ranges(self):
        paragraphs = []
        for number in range(6):
            paragraphs.extend(["paragraph %d line one" % number, "paragraph %d line two" % number, ""])
        text = "# Big\n" + "\n".join(paragraphs)
        chunks = kb.chunk_markdown(text, "f.md", 100)
        self.assertGreater(len(chunks), 2)
        lines = text.split("\n")
        previous_end = 0
        for start, end, breadcrumb, body, _ in chunks:
            self.assertEqual(breadcrumb, "Big")
            self.assertGreater(start, previous_end)
            self.assertEqual(body, "\n".join(lines[start - 1:end]) if start > 1 else "\n".join(lines[1:end]))
            previous_end = end
        self.assertEqual(chunks[0][0], 1)

    def test_long_paragraph_split_at_line_boundaries(self):
        lines = ["line %03d xxxxxxxxxxxxxxxxxxxx" % number for number in range(20)]
        text = "# H\n" + "\n".join(lines)
        chunks = kb.chunk_markdown(text, "f.md", 120)
        self.assertGreater(len(chunks), 3)
        rebuilt = []
        for _, _, _, body, _ in chunks:
            for line in body.split("\n"):
                self.assertIn(line, lines)
                rebuilt.append(line)
        self.assertEqual(rebuilt, lines)

    def test_no_heading_file_uses_file_name(self):
        chunks = kb.chunk_markdown("just text\nmore text\n", "plain.md", 1500)
        self.assertEqual(len(chunks), 1)
        self.assertEqual((chunks[0][0], chunks[0][1], chunks[0][2]), (1, 2, "plain.md"))

    def test_preamble_before_first_heading(self):
        chunks = kb.chunk_markdown(text_of("preface line", "", "# Title", "body"), "pre.md", 1500)
        self.assertEqual([(c[0], c[1], c[2]) for c in chunks], [(1, 1, "pre.md"), (3, 4, "Title")])

    def test_empty_and_whitespace(self):
        self.assertEqual(kb.chunk_markdown("", "e.md", 1500), [])
        self.assertEqual(kb.chunk_markdown("  \n\n \t\n", "e.md", 1500), [])

    def test_heading_without_body_skipped(self):
        chunks = kb.chunk_markdown(text_of("# A", "## B", "body"), "f.md", 1500)
        self.assertEqual([c[2] for c in chunks], ["A > B"])

    def test_crlf_lines(self):
        chunks = kb.chunk_markdown("# T\r\nalpha\r\nbeta\r\n", "f.md", 1500)
        self.assertEqual(chunks[0][3], "alpha\nbeta")
        self.assertEqual((chunks[0][0], chunks[0][1]), (1, 3))

    def test_level_five_is_body(self):
        chunks = kb.chunk_markdown(text_of("# A", "##### five", "text"), "f.md", 1500)
        self.assertEqual(len(chunks), 1)
        self.assertIn("##### five", chunks[0][3])

    def test_hash_is_whitespace_normalised(self):
        first = kb.chunk_markdown("# A\nhello   world\n", "a.md", 1500)[0][4]
        second = kb.chunk_markdown("# B\nhello\nworld\n", "b.md", 1500)[0][4]
        self.assertEqual(first, second)


class DataShapeTests(KbCase):
    def test_edge_files_do_not_raise(self):
        self.make_file("proj/empty.md", "")
        self.make_file("proj/blank.md", "  \n\n\t\n")
        self.make_file("proj/bad.md", b"# Bad\nvalid text \xff\xfe broken \x80 end\n", raw=True)
        self.make_file("proj/crlf.md", b"# Win\r\nwindows endings here\r\n", raw=True)
        self.make_file("proj/bilingual.md", "# Mixed\nHello world नमस्ते العربية marker\n")
        self.make_file("proj/huge.md", "# Huge\n" + "word " * 20000)
        self.write_config(max_file_bytes=5000)
        code, out, err = self.run_kb("index", "--rebuild")
        self.assertEqual(code, 0)
        self.assertIn("invalid utf-8", err)
        conn = sqlite3.connect(self.db)
        paths = {row[0] for row in conn.execute("SELECT path FROM files")}
        self.assertNotIn(os.path.join(self.root, "proj/huge.md"), paths)
        self.assertIn(os.path.join(self.root, "proj/empty.md"), paths)
        chunk_count = conn.execute("SELECT count(*) FROM chunk_rows WHERE path=?", (os.path.join(self.root, "proj/empty.md"),)).fetchone()[0]
        self.assertEqual(chunk_count, 0)
        conn.close()
        code, out, _ = self.search("windows endings")
        self.assertIn("crlf.md:1-2", out)
        code, out, _ = self.search("marker")
        self.assertIn("bilingual.md", out)
        code, out, _ = self.search("नमस्ते")
        self.assertIn("bilingual.md", out)
        code, out, _ = self.search("valid text")
        self.assertIn("bad.md", out)

    def test_unreadable_file_falls_back(self):
        path = self.make_file("proj/secret.md", "# S\nunreadable text\n")
        os.chmod(path, 0)
        self.addCleanup(os.chmod, path, 0o644)
        if os.access(path, os.R_OK):
            self.skipTest("running with privileges that ignore file modes")
        code, out, err = self.run_kb("index", "--rebuild")
        self.assertEqual(code, 0)
        self.assertIn("unreadable", err)

    def test_outline_missing_file(self):
        code, out, err = self.run_kb("outline", os.path.join(self.tmp, "nope.md"))
        self.assertEqual(code, 1)
        self.assertIn("cannot read", err)


class SearchTests(KbCase):
    def test_finds_known_phrase(self):
        self.make_file("alpha/a.md", text_of("# Guide", "", "## Tunnel setup", "Run the cloudflared tunnel under launchd."))
        code, out, _ = self.search("cloudflared tunnel", "--scope", os.path.join(self.root, "alpha"))
        self.assertEqual(code, 0)
        self.assertIn("a.md:3-4  Guide > Tunnel setup", out)
        self.assertEqual(len(out.strip().split("\n")), 2)

    def test_no_results_and_usage(self):
        self.make_file("alpha/a.md", "# A\nsomething\n")
        code, out, _ = self.search("zzzqqqnonexistent")
        self.assertEqual((code, out.strip()), (0, "no results"))
        code, out, err = self.run_kb("search")
        self.assertEqual(code, 2)
        self.assertIn("usage", err)

    def test_fusion_ranks_double_match_first(self):
        self.make_file("alpha/a.md", text_of("# One", "retention cap documentation only here", "", "# Two", "retention cap and also call log rotation", "", "# Three", "call log rotation alone"))
        code, out, _ = self.search("retention cap", "call log rotation", "--scope", os.path.join(self.root, "alpha"))
        first = out.split("\n")[0]
        self.assertIn("Two", first)

    def test_scope_and_other_fill(self):
        self.make_file("alpha/a.md", "# Alpha\nzebra stripes here\n")
        self.make_file("beta/b.md", "# Beta\nzebra herd elsewhere\n")
        scope = os.path.join(self.root, "alpha")
        code, out, _ = self.search("zebra", "--scope", scope, "-k", "1")
        self.assertIn("a.md", out)
        self.assertNotIn("b.md", out)
        code, out, _ = self.search("zebra", "--scope", scope, "-k", "5")
        lines = out.split("\n")
        self.assertNotIn("[other:", lines[0])
        beta_line = [line for line in lines if "b.md" in line][0]
        self.assertIn("[other: %s]" % os.path.join(self.root, "beta"), beta_line)
        code, out, _ = self.search("zebra", "--all")
        self.assertNotIn("[other:", out)
        self.assertIn("a.md", out)
        self.assertIn("b.md", out)

    def test_outside_any_root_behaves_as_all(self):
        self.make_file("alpha/a.md", "# Alpha\nzebra stripes\n")
        code, out, _ = self.search("zebra", "--scope", self.tmp)
        self.assertIn("a.md", out)
        self.assertNotIn("[other:", out)

    def test_duplicates_collapse_scope_preferred(self):
        body = "# Handoff\nidentical quokka paragraph text\n"
        self.make_file("alpha/H.md", body)
        self.make_file("beta/H.md", body, bump=5000)
        self.make_file("gamma/H.md", body)
        scope = os.path.join(self.root, "alpha")
        code, out, _ = self.search("quokka", "--scope", scope)
        lines = [line for line in out.split("\n") if line.startswith("[")]
        self.assertEqual(len(lines), 1)
        self.assertIn(os.path.join(self.root, "alpha", "H.md"), lines[0])
        self.assertIn("(+2 copies)", lines[0])
        code, out, _ = self.search("quokka", "--all")
        lines = [line for line in out.split("\n") if line.startswith("[")]
        self.assertEqual(len(lines), 1)
        self.assertIn(os.path.join(self.root, "beta", "H.md"), lines[0])

    def test_special_character_queries(self):
        self.make_file("alpha/a.md", "# Env\nCALL_LOG_MAX_ENTRIES caps logs for com.omniroute.serve service\n")
        queries = ["-", ":", "*", "(", ")", "'", '"', "CALL_LOG_MAX_ENTRIES", "com.omniroute.serve", "", "a AND", "NEAR(", '"unterminated phrase', "col:val", "foo-bar", "^x", "{}", "\\"]
        for query in queries:
            code, out, err = self.search(query)
            self.assertEqual(code, 0, query)
            self.assertNotIn("Traceback", err)
        code, out, _ = self.search("CALL_LOG_MAX_ENTRIES")
        self.assertIn("a.md", out)
        code, out, _ = self.search("com.omniroute.serve")
        self.assertIn("a.md", out)

    def test_prefix_retry(self):
        self.make_file("alpha/a.md", "# T\nconfiguration notes\n")
        code, out, _ = self.search("configur")
        self.assertIn("a.md", out)

    def test_full_prints_body_indented(self):
        self.make_file("alpha/a.md", "# T\nline one\nline two\n")
        code, out, _ = self.search("line", "--full")
        self.assertIn("\n    line one\n    line two", out)

    def test_porter_stemming(self):
        self.make_file("alpha/a.md", "# T\nrunning tunnels everywhere\n")
        code, out, _ = self.search("tunnel")
        self.assertIn("a.md", out)

    def test_vanished_file_skipped(self):
        path = self.make_file("alpha/a.md", "# T\nephemeral kiwi\n")
        self.make_file("beta/b.md", "# T\nother kiwi\n")
        self.run_kb("index", "--rebuild")
        os.remove(path)
        code, out, err = self.search("kiwi", "--all")
        self.assertEqual(code, 0)
        self.assertNotIn("a.md", out)
        self.assertIn("b.md", out)


class RefreshTests(KbCase):
    def test_edit_delete_add(self):
        scope = os.path.join(self.root, "alpha")
        path = self.make_file("alpha/a.md", "# T\noriginal giraffe text\n")
        gone = self.make_file("alpha/gone.md", "# G\nvanishing ocelot text\n")
        self.search("giraffe", "--scope", scope)
        self.make_file("alpha/a.md", "# T\nreplacement lemur text here\n", bump=100)
        code, out, _ = self.search("lemur", "--scope", scope)
        self.assertIn("a.md", out)
        code, out, _ = self.search("giraffe", "--scope", scope)
        self.assertEqual(out.strip(), "no results")
        os.remove(gone)
        code, out, _ = self.search("ocelot", "--scope", scope)
        self.assertEqual(out.strip(), "no results")
        conn = sqlite3.connect(self.db)
        left = conn.execute("SELECT count(*) FROM chunk_rows WHERE path=?", (gone,)).fetchone()[0]
        conn.close()
        self.assertEqual(left, 0)
        self.make_file("alpha/new.md", "# N\nfresh pangolin entry\n")
        code, out, _ = self.search("pangolin", "--scope", scope)
        self.assertEqual(out.strip(), "no results")
        self.write_config(scope_scan_minutes=0.0001)
        import time
        time.sleep(0.05)
        code, out, _ = self.search("pangolin", "--scope", scope)
        self.assertIn("new.md", out)

    def test_exclude_dirs_not_descended(self):
        self.make_file("alpha/node_modules/pkg/readme.md", "# X\nhidden walrus\n")
        self.make_file("alpha/docs/.git/notes.md", "# X\nhidden walrus too\n")
        self.make_file("alpha/ok.md", "# X\nvisible walrus\n")
        code, out, _ = self.search("walrus", "--all")
        self.assertIn("ok.md", out)
        self.assertNotIn("node_modules", out)
        self.assertNotIn(".git", out)

    def test_symlinked_dir_not_followed(self):
        outside = os.path.join(self.tmp, "outside")
        os.makedirs(outside)
        with open(os.path.join(outside, "o.md"), "w") as handle:
            handle.write("# O\nlinked narwhal\n")
        os.makedirs(os.path.join(self.root, "alpha"))
        os.symlink(outside, os.path.join(self.root, "alpha", "link"))
        code, out, _ = self.search("narwhal", "--all")
        self.assertEqual(out.strip(), "no results")


class RecoveryTests(KbCase):
    def test_missing_config(self):
        os.remove(self.config_file)
        code, out, err = self.search("anything")
        self.assertEqual(code, 0)
        self.assertIn("config missing", err)

    def test_malformed_config(self):
        with open(self.config_file, "w") as handle:
            handle.write("{not json")
        code, out, err = self.search("anything")
        self.assertEqual(code, 0)
        self.assertIn("malformed", err)

    def test_wrong_typed_config_keys(self):
        with open(self.config_file, "w") as handle:
            json.dump({"roots": "notalist", "chunk_chars": "big", "extensions": [1]}, handle)
        config = kb.load_config()
        self.assertEqual(config["chunk_chars"], 1500)
        self.assertEqual(config["extensions"], [".md", ".mdx"])

    def test_config_not_an_object(self):
        with open(self.config_file, "w") as handle:
            handle.write("[1, 2]")
        code, out, err = self.search("anything")
        self.assertEqual(code, 0)
        self.assertIn("not an object", err)

    def test_corrupt_database_rebuilds(self):
        self.make_file("alpha/a.md", "# T\nresilient axolotl\n")
        self.run_kb("index", "--rebuild")
        with open(self.db, "wb") as handle:
            handle.write(b"garbage bytes that are not sqlite" * 50)
        for suffix in ("-wal", "-shm"):
            if os.path.exists(self.db + suffix):
                os.remove(self.db + suffix)
        code, out, err = self.search("axolotl", "--all")
        self.assertEqual(code, 0)
        self.assertIn("rebuilding", err)
        self.assertIn("a.md", out)

    def test_corrupt_database_status(self):
        with open(self.db, "wb") as handle:
            handle.write(b"garbage" * 100)
        code, out, err = self.run_kb("status")
        self.assertEqual(code, 0)
        self.assertIn("files:", out)


class ProjectMappingTests(KbCase):
    def test_project_labels(self):
        roots = [self.root]
        self.assertEqual(kb.project_for_path(self.root + "/proj/backend/docs/x.md", roots), self.root + "/proj")
        self.assertEqual(kb.project_for_path(self.root + "/top.md", roots), self.root)
        self.assertIsNone(kb.project_for_path("/elsewhere/x.md", roots))

    def test_encoding(self):
        self.assertEqual(kb.encode_directory("/home/testuser/work/proj-ai-r&d"), "-home-testuser-work-proj-ai-r-d")

    def test_memory_longest_prefix(self):
        projects = [("/x/work/proj", kb.encode_directory("/x/work/proj")), ("/x/work/proj-sandbox", kb.encode_directory("/x/work/proj-sandbox"))]
        path = lambda enc: "/home/.claude/projects/%s/memory/m.md" % enc
        self.assertEqual(kb.memory_project(path("-x-work-proj-sandbox"), projects), "/x/work/proj-sandbox")
        self.assertEqual(kb.memory_project(path("-x-work-proj"), projects), "/x/work/proj")
        self.assertEqual(kb.memory_project(path("-x-work-proj-sandbox-sub"), projects), "/x/work/proj-sandbox")
        self.assertEqual(kb.memory_project(path("-x-work-proj-other"), projects), "/x/work/proj")
        self.assertEqual(kb.memory_project(path("-x-work-projx"), projects), "global")
        self.assertEqual(kb.memory_project(path("-y-other"), projects), "global")

    def test_memory_and_extra_files_indexed_with_projects(self):
        os.makedirs(os.path.join(self.root, "proj"))
        os.makedirs(os.path.join(self.root, "proj-sandbox"))
        memory_dir = os.path.join(self.home, "projects", kb.encode_directory(os.path.join(self.root, "proj-sandbox")), "memory")
        os.makedirs(memory_dir)
        with open(os.path.join(memory_dir, "m.md"), "w") as handle:
            handle.write("# Mem\nremembered platypus\n")
        extra = os.path.join(self.tmp, "CLAUDE.md")
        with open(extra, "w") as handle:
            handle.write("# Rules\nglobal capybara rule\n")
        self.write_config(extra_files=[extra])
        self.run_kb("index", "--rebuild")
        conn = sqlite3.connect(self.db)
        rows = dict(conn.execute("SELECT path, project FROM files"))
        conn.close()
        self.assertEqual(rows[os.path.join(memory_dir, "m.md")], os.path.join(self.root, "proj-sandbox"))
        self.assertEqual(rows[extra], "global")
        code, out, _ = self.search("capybara", "--scope", os.path.join(self.root, "proj"))
        self.assertIn("CLAUDE.md", out)
        self.assertNotIn("[other:", out)

    def test_derive_scope(self):
        config = {"roots": [self.root]}
        os.makedirs(os.path.join(self.root, "proj", "deep", "dir"))
        self.assertEqual(kb.derive_scope(config, os.path.join(self.root, "proj", "deep", "dir")), os.path.join(self.root, "proj"))
        self.assertIsNone(kb.derive_scope(config, self.root))
        self.assertIsNone(kb.derive_scope(config, self.tmp))


class OutlineTests(KbCase):
    def test_outline_ranges_and_depth(self):
        path = self.make_file("alpha/o.md", text_of("# Top", "intro", "## A", "a body", "### A1", "deep", "## B", "b body"))
        code, out, _ = self.run_kb("outline", path)
        lines = out.split("\n")
        self.assertEqual(code, 0)
        self.assertTrue(lines[0].startswith("1-8  Top"))
        self.assertTrue(lines[1].startswith("3-6    A  ("))
        self.assertTrue(lines[2].startswith("7-8    B  ("))
        self.assertEqual(len([line for line in lines if line]), 3)
        code, out, _ = self.run_kb("outline", path, "--depth", "3")
        self.assertIn("5-6      A1", out)
        code, out, _ = self.run_kb("outline", path, "--depth", "1")
        self.assertEqual(len([line for line in out.split("\n") if line]), 1)

    def test_outline_no_headings(self):
        path = self.make_file("alpha/n.md", "one\ntwo\nthree\n")
        code, out, _ = self.run_kb("outline", path)
        self.assertEqual(out.strip(), "1-3  n.md  (13)")


def file_digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha1(handle.read()).hexdigest()


class DatabaseSafetyTests(KbCase):
    def test_existing_markdown_file_refused(self):
        target = os.path.join(self.tmp, "doc.md")
        with open(target, "w") as handle:
            handle.write("# Precious\nkeep me\n")
        before = file_digest(target)
        os.environ["KB_DB"] = target
        for argv in (("status",), ("index",), ("index", "--rebuild"), ("search", "keep")):
            code, out, err = self.run_kb(*argv)
            self.assertEqual(code, 1, argv)
            self.assertIn("refusing", err)
            self.assertEqual(file_digest(target), before)

    def test_directory_refused(self):
        target = os.path.join(self.tmp, "folder.sqlite")
        os.makedirs(target)
        os.environ["KB_DB"] = target
        code, out, err = self.run_kb("status")
        self.assertEqual(code, 1)
        self.assertTrue(os.path.isdir(target))

    def test_nonexistent_path_with_other_extension_refused(self):
        target = os.path.join(self.tmp, "newindex.txt")
        os.environ["KB_DB"] = target
        code, out, err = self.run_kb("index")
        self.assertEqual(code, 1)
        self.assertFalse(os.path.exists(target))

    def test_foreign_sqlite_database_untouched(self):
        target = os.path.join(self.tmp, "foreign.sqlite")
        conn = sqlite3.connect(target)
        conn.execute("CREATE TABLE people(name TEXT)")
        conn.execute("INSERT INTO people VALUES('ada')")
        conn.commit()
        conn.close()
        before = file_digest(target)
        os.environ["KB_DB"] = target
        for argv in (("status",), ("index", "--rebuild"), ("search", "ada")):
            code, out, err = self.run_kb(*argv)
            self.assertEqual(code, 1, argv)
            self.assertIn("did not create", err)
            self.assertEqual(file_digest(target), before)
        self.assertEqual(os.listdir(self.tmp).count("foreign.sqlite-wal"), 0)

    def test_garbage_sqlite_file_rebuilt(self):
        self.make_file("alpha/a.md", "# T\nrecoverable heron\n")
        with open(self.db, "wb") as handle:
            handle.write(b"SQLite format 3 but truncated")
        code, out, err = self.search("heron", "--all")
        self.assertEqual(code, 0)
        self.assertIn("a.md", out)
        self.assertIn("corrupt", err)

    def test_legacy_index_without_marker_is_adopted(self):
        self.make_file("alpha/a.md", "# T\nlegacy ibis\n")
        self.run_kb("index", "--rebuild")
        conn = sqlite3.connect(self.db)
        conn.execute("DELETE FROM meta WHERE key='kb_schema'")
        conn.commit()
        conn.close()
        code, out, err = self.search("ibis", "--all")
        self.assertEqual(code, 0)
        self.assertIn("a.md", out)
        conn = sqlite3.connect(self.db)
        marker = conn.execute("SELECT value FROM meta WHERE key='kb_schema'").fetchone()
        conn.close()
        self.assertIsNotNone(marker)

    def test_readonly_database_still_searchable(self):
        self.make_file("alpha/a.md", "# T\noriginal stork text\n")
        self.run_kb("index", "--rebuild")
        conn = sqlite3.connect(self.db)
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        conn.close()
        os.chmod(self.db, 0o444)
        self.addCleanup(os.chmod, self.db, 0o644)
        self.make_file("alpha/a.md", "# T\nchanged crane text\n", bump=500)
        code, out, err = self.search("stork", "--scope", os.path.join(self.root, "alpha"))
        self.assertEqual(code, 0)
        self.assertIn("a.md", out)
        self.assertIn("could not be updated", err)
        self.assertTrue(os.path.exists(self.db))

    def test_non_corruption_errors_do_not_delete(self):
        self.assertFalse(kb.is_corruption(sqlite3.OperationalError("attempt to write a readonly database")))
        self.assertFalse(kb.is_corruption(sqlite3.OperationalError("database or disk is full")))
        self.assertFalse(kb.is_corruption(sqlite3.OperationalError("disk I/O error")))
        self.assertTrue(kb.is_corruption(sqlite3.DatabaseError("file is not a database")))
        self.assertTrue(kb.is_corruption(sqlite3.DatabaseError("database disk image is malformed")))


class ConcurrencyTests(KbCase):
    def spawn(self, *argv):
        return subprocess.Popen([KB_PATH] + list(argv), stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)

    def populate(self, count):
        for number in range(count):
            body = ["# Doc %d" % number]
            for section in range(12):
                body.append("## Section %d" % section)
                body.append("filler words about topic %d number %d " % (number, section) + "lorem ipsum dolor " * 20)
            if number == 7:
                body.append("## Special\nuniquelynamedmarker content for the concurrency check")
            self.make_file("proj%d/doc%d.md" % (number % 5, number), "\n".join(body) + "\n")

    def test_searches_during_in_place_rebuild(self):
        self.populate(120)
        code, _, _ = self.run_kb("index", "--rebuild")
        self.assertEqual(code, 0)
        for _ in range(3):
            stop = threading.Event()
            results = []
            lock = threading.Lock()

            def worker():
                while not stop.is_set():
                    process = self.spawn("search", "uniquelynamedmarker", "--all")
                    out, err = process.communicate()
                    with lock:
                        results.append((process.returncode, out, err))

            threads = [threading.Thread(target=worker) for _ in range(6)]
            for thread in threads:
                thread.start()
            rebuild = self.spawn("index", "--rebuild")
            rebuild_out, rebuild_err = rebuild.communicate()
            stop.set()
            for thread in threads:
                thread.join()
            self.assertEqual(rebuild.returncode, 0, rebuild_err)
            self.assertGreaterEqual(len(results), 6)
            for returncode, out, err in results:
                self.assertEqual(returncode, 0, err)
                self.assertIn("doc7.md", out)
        self.assertTrue(os.path.exists(self.db))

    def test_first_scan_stampede(self):
        self.populate(60)
        processes = [self.spawn("search", "uniquelynamedmarker", "--all") for _ in range(6)]
        outputs = [process.communicate() for process in processes]
        first_scans = 0
        for process, (out, err) in zip(processes, outputs):
            self.assertEqual(process.returncode, 0, err)
            self.assertIn("doc7.md", out)
            first_scans += err.count("running first full scan")
        self.assertEqual(first_scans, 1)


class ScopeWarningTests(KbCase):
    def test_nonexistent_scope_warns_and_searches_all(self):
        self.make_file("alpha/a.md", "# A\nzebra stripes\n")
        missing = os.path.join(self.root, "alpha", "does-not-exist")
        code, out, err = self.search("zebra", "--scope", missing)
        self.assertEqual(code, 0)
        self.assertIn("a.md", out)
        self.assertNotIn("[other:", out)
        self.assertIn(missing, err)
        self.assertIn("searching all projects", err)

    def test_unresolvable_scope_warns(self):
        self.make_file("alpha/a.md", "# A\nzebra stripes\n")
        code, out, err = self.search("zebra", "--scope", self.tmp)
        self.assertEqual(code, 0)
        self.assertIn("a.md", out)
        self.assertIn("searching all projects", err)

    def test_all_flag_does_not_warn(self):
        self.make_file("alpha/a.md", "# A\nzebra stripes\n")
        code, out, err = self.search("zebra", "--all")
        self.assertNotIn("searching all projects", err)


class QueryTermTests(KbCase):
    def test_all_words_kept_including_common_ones(self):
        self.assertEqual(kb.parse_terms("how does the tunnel work"), ["how", "does", "the", "tunnel", "work"])

    def test_quoted_phrase_kept(self):
        self.assertEqual(kb.parse_terms('"how to" setup'), ["how to", "setup"])

    def test_question_style_query_finds_target(self):
        self.make_file("alpha/a.md", text_of("# Target", "the cloudflared tunnel restarts under launchd"))
        code, out, _ = self.search("how does the tunnel get restarted", "--all")
        self.assertIn("Target", out.split("\n")[0])


class ArgumentTests(KbCase):
    def test_double_dash_forms(self):
        self.make_file("alpha/a.md", "# A\nthe -foo flag and -x flag\n")
        code, out, err = self.run_kb("search", "--", "-foo")
        self.assertEqual(code, 0, err)
        self.assertIn("a.md", out)
        code, out, err = self.run_kb("search", "-k", "2", "--", "-x")
        self.assertEqual(code, 0, err)
        self.assertIn("a.md", out)
        code, out, err = self.run_kb("search", "--all", "--", "-foo", "flag")
        self.assertEqual(code, 0, err)

    def test_outline_nul_bytes(self):
        path = self.make_file("alpha/nul.md", b"# T\nbody\x00more\n", raw=True)
        code, out, err = self.run_kb("outline", path)
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("NUL", err)

    def test_outline_depth_zero_is_one(self):
        path = self.make_file("alpha/o.md", text_of("# Top", "x", "## Sub", "y"))
        code, out, _ = self.run_kb("outline", path, "--depth", "0")
        self.assertEqual(len([line for line in out.split("\n") if line]), 1)

    def test_k_zero_is_one_and_cap(self):
        for number in range(8):
            self.make_file("alpha/f%d.md" % number, "# H%d\nsharedword number %d\n" % (number, number))
        code, out, _ = self.search("sharedword", "--all", "-k", "0")
        self.assertEqual(len([line for line in out.split("\n") if line.startswith("[")]), 1)
        code, out, _ = self.search("sharedword", "--all", "-k", "9999")
        self.assertEqual(len([line for line in out.split("\n") if line.startswith("[")]), 8)
        self.assertEqual(kb.MAX_RESULTS, 50)


class SnippetTests(unittest.TestCase):
    def test_snippet_centres_on_match(self):
        body = ("filler " * 100) + "target keyword here " + ("filler " * 100)
        snippet = kb.make_snippet(body, ["keyword"])
        self.assertIn("keyword", snippet)
        self.assertLessEqual(len(snippet), 240)

    def test_short_body_unchanged(self):
        self.assertEqual(kb.make_snippet("a  b\n c", ["a"]), "a b c")

    def test_parse_terms(self):
        self.assertEqual(kb.parse_terms('foo "bar baz" - ( )'), ["foo", "bar baz"])
        self.assertEqual(kb.parse_terms(""), [])
        self.assertEqual(kb.quote_term('a"b'), '"a""b"')


if __name__ == "__main__":
    unittest.main()
