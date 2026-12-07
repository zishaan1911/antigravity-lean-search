#!/usr/bin/env python3
"""Token-lean code search for AI agents.

Prints only as much as the result count deserves:
  many files  -> per-file match counts (top N) + a hint to narrow
  few hits    -> matching lines (line numbers, long lines truncated)

Usage:
  python find.py PATTERN [PATH] [-g GLOB] [-t EXT] [-w] [-i] [-F] [-C N] [--tests]
  python find.py --files GLOB [PATH]        # find files by name
  python find.py --outline FILE             # list def/class/function lines only

Uses ripgrep (rg) when installed, otherwise a pure-Python fallback.
"""
import argparse
import fnmatch
import os
import re
import shutil
import subprocess
import sys

NOISE_DIRS = {
    "node_modules", ".git", "dist", "build", "out", "target", "vendor",
    "__pycache__", ".venv", "venv", "env", ".next", ".nuxt", "coverage",
    ".gradle", ".idea", ".vscode", "bin", "obj", ".mypy_cache",
    ".pytest_cache", ".tox", ".cache", ".turbo", ".parcel-cache",
}
NOISE_FILES = (
    "*.min.js", "*.min.css", "*.map", "*.lock", "package-lock.json",
    "pnpm-lock.yaml", "yarn.lock", "poetry.lock", "Cargo.lock", "go.sum",
    "*.svg", "*.png", "*.jpg", "*.jpeg", "*.gif", "*.ico", "*.pdf",
    "*.woff", "*.woff2", "*.ttf", "*.zip", "*.gz", "*.exe", "*.dll",
    "*.so", "*.pyc", "*.class", "*.jar", "*.bin", "*.db", "*.sqlite",
)
TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs", "fixtures", "testdata"}
TEST_FILES = ("test_*", "*_test.*", "*.test.*", "*.spec.*", "*_spec.*", "*Test.java", "*Tests.cs")

MAX_COLS = 160          # truncate long lines
LINE_LIMIT = 15         # show lines only when total hits <= this
FILE_LIMIT = 15         # max files listed in count mode
OUTLINE_LIMIT = 80

OUTLINE_RE = re.compile(
    r"^\s*(export\s+)?(default\s+)?(async\s+)?"
    r"(def|class|function|func|fn|interface|type|enum|struct|impl|trait|module|"
    r"public|private|protected|internal|static|const\s+\w+\s*=\s*(async\s*)?\(|"
    r"(let|var)\s+\w+\s*=\s*(async\s*)?\()\b"
)


def out(s=""):
    sys.stdout.write(s + "\n")


def trunc(s):
    s = s.rstrip("\r\n")
    return s if len(s) <= MAX_COLS else s[: MAX_COLS - 3] + "..."


def rel(p, root):
    if not os.path.isabs(p):
        p = p.replace("\\", "/")
        return p[2:] if p.startswith("./") else p
    try:
        r = os.path.relpath(p, root)
    except ValueError:
        r = p
    return r.replace("\\", "/")


# ---------------- ripgrep backend ----------------

def rg_base(a):
    cmd = ["rg", "-H", "--no-heading", "--color", "never", "--max-columns", str(MAX_COLS),
           "--max-columns-preview"]
    for d in NOISE_DIRS:
        cmd += ["-g", "!**/%s/**" % d]
    for f in NOISE_FILES:
        cmd += ["-g", "!%s" % f]
    if not a.tests:
        for d in TEST_DIRS:
            cmd += ["-g", "!**/%s/**" % d]
        for t in TEST_FILES:
            cmd += ["-g", "!%s" % t]
    if a.glob:
        for g in a.glob:
            cmd += ["-g", g]
    if a.type:
        for t in a.type:
            cmd += ["-g", "*.%s" % t.lstrip(".")]
    if a.word:
        cmd.append("-w")
    if a.ignore_case:
        cmd.append("-i")
    if a.fixed:
        cmd.append("-F")
    return cmd


def rg_counts(a):
    cmd = rg_base(a) + ["-c", "--", a.pattern, a.path]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    counts = []
    for line in p.stdout.splitlines():
        f, _, n = line.rpartition(":")
        if f and n.isdigit():
            counts.append((f, int(n)))
    return counts


def rg_lines(a, files):
    cmd = rg_base(a) + ["-n"]
    if a.context:
        cmd += ["-C", str(a.context)]
    cmd += ["--", a.pattern] + files
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return [trunc(l) for l in p.stdout.splitlines()]


# ---------------- pure-Python fallback ----------------

def walk(root, a, name_glob=None):
    if os.path.isfile(root):
        yield root
        return
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in NOISE_DIRS and not d.startswith(".")]
        for fn in fns:
            if any(fnmatch.fnmatch(fn, g) for g in NOISE_FILES):
                continue
            full = os.path.join(dp, fn)
            r = rel(full, root)
            if name_glob is not None:
                if fnmatch.fnmatch(fn, name_glob) or fnmatch.fnmatch(r, name_glob):
                    yield full
                continue
            if not a.tests and (set(r.split("/")[:-1]) & TEST_DIRS
                                or any(fnmatch.fnmatch(fn, t) for t in TEST_FILES)):
                continue
            if a.glob and not any(fnmatch.fnmatch(fn, g) or fnmatch.fnmatch(r, g) for g in a.glob):
                continue
            if a.type and not any(fn.endswith("." + t.lstrip(".")) for t in a.type):
                continue
            yield full


def py_regex(a):
    pat = re.escape(a.pattern) if a.fixed else a.pattern
    if a.word:
        pat = r"\b(?:%s)\b" % pat
    return re.compile(pat, re.IGNORECASE if a.ignore_case else 0)


def read_lines(path):
    try:
        with open(path, "rb") as fh:
            data = fh.read(2_000_000)
        if b"\0" in data[:8000]:
            return None
        return data.decode("utf-8", errors="replace").splitlines()
    except OSError:
        return None


def py_counts(a, rx):
    counts = []
    for f in walk(a.path, a):
        lines = read_lines(f)
        if not lines:
            continue
        n = sum(1 for l in lines if rx.search(l))
        if n:
            counts.append((f, n))
    return counts


def py_lines(a, rx, files):
    res = []
    for f in files:
        lines = read_lines(f) or []
        hits = [i for i, l in enumerate(lines) if rx.search(l)]
        shown = set()
        for i in hits:
            lo, hi = max(0, i - a.context), min(len(lines), i + a.context + 1)
            for j in range(lo, hi):
                if j in shown:
                    continue
                shown.add(j)
                sep = ":" if j == i or j in hits else "-"
                res.append(trunc("%s%s%d%s%s" % (f, sep, j + 1, sep, lines[j])))
    return res


# ---------------- modes ----------------

def mode_search(a):
    use_rg = shutil.which("rg") is not None and not os.environ.get("LEAN_FIND_NO_RG")
    rx = None
    if use_rg:
        counts = rg_counts(a)
    else:
        try:
            rx = py_regex(a)
        except re.error as e:
            out("bad regex: %s (retry with -F for a literal string)" % e)
            return 2
        counts = py_counts(a, rx)

    if not counts:
        hint = "" if a.tests else " (tests excluded; add --tests)"
        out("0 matches for %r in %s%s" % (a.pattern, a.path, hint))
        return 1

    total = sum(n for _, n in counts)
    counts.sort(key=lambda x: (-x[1], x[0]))
    root = a.path if os.path.isdir(a.path) else os.path.dirname(a.path) or "."

    if total <= LINE_LIMIT or a.lines:
        files = [f for f, _ in counts[:FILE_LIMIT]]
        lines = rg_lines(a, files) if use_rg else py_lines(a, rx, files)
        if a.lines and len(lines) > LINE_LIMIT * 4:
            lines = lines[: LINE_LIMIT * 4] + ["... (%d more lines cut; narrow PATH/-g)" % (len(lines) - LINE_LIMIT * 4)]
        for l in lines:
            out(rel(l, root))
        return 0

    out("%d matches in %d files; showing counts (narrow to <=%d hits to see lines):" % (total, len(counts), LINE_LIMIT))
    for f, n in counts[:FILE_LIMIT]:
        out("%5d  %s" % (n, rel(f, root)))
    if len(counts) > FILE_LIMIT:
        out("  ... %d more files" % (len(counts) - FILE_LIMIT))
    out("narrow with: a sub-PATH, -g '*.py', -t ts, -w, or a definition pattern like 'def NAME|function NAME|class NAME'")
    return 0


def mode_files(a):
    root = a.path
    hits = []
    for f in walk(root, a, name_glob=a.files):
        hits.append(rel(f, root))
        if len(hits) > 40:
            break
    if not hits:
        out("no files match %r under %s" % (a.files, root))
        return 1
    for h in hits[:40]:
        out(h)
    if len(hits) > 40:
        out("... more; narrow the glob or PATH")
    return 0


def mode_outline(a):
    lines = read_lines(a.outline)
    if lines is None:
        out("cannot read %s" % a.outline)
        return 1
    shown = 0
    for i, l in enumerate(lines):
        if OUTLINE_RE.match(l):
            out("%d: %s" % (i + 1, trunc(l.strip())))
            shown += 1
            if shown >= OUTLINE_LIMIT:
                out("... outline cut at %d entries" % OUTLINE_LIMIT)
                break
    out("(%d lines total)" % len(lines))
    return 0


def main():
    p = argparse.ArgumentParser(description="Token-lean code search")
    p.add_argument("pattern", nargs="?", help="regex (or literal with -F)")
    p.add_argument("path", nargs="?", default=".", help="dir or file to search (default .)")
    p.add_argument("-g", "--glob", action="append", help="only files matching glob (repeatable)")
    p.add_argument("-t", "--type", action="append", help="only this extension, e.g. py (repeatable)")
    p.add_argument("-w", "--word", action="store_true", help="whole-word match")
    p.add_argument("-i", "--ignore-case", action="store_true")
    p.add_argument("-F", "--fixed", action="store_true", help="literal string, not regex")
    p.add_argument("-C", "--context", type=int, default=0, help="context lines (only when hits are few)")
    p.add_argument("--tests", action="store_true", help="include test/spec/fixture files")
    p.add_argument("--lines", action="store_true", help="force line output (capped)")
    p.add_argument("--files", metavar="GLOB", help="find files by name instead of content")
    p.add_argument("--outline", metavar="FILE", help="print only definition lines of FILE")
    a = p.parse_args()
    a.context = max(0, min(a.context, 5))

    if a.outline:
        return mode_outline(a)
    if a.files:
        if a.pattern and a.path == ".":
            a.path = a.pattern
        return mode_files(a)
    if not a.pattern:
        p.print_usage()
        return 2
    return mode_search(a)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    sys.exit(main())
