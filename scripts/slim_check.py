#!/usr/bin/env python3
"""Mechanical guard for the repo-slim skill: compare the working tree (staged, unstaged and
untracked files) with a baseline git ref.

Always FAIL: a keep/frozen path deleted or renamed away; a <!-- slim:keep --> block changed.
--slim     also FAIL on any change, addition or move into a frozen path, and on a weakened
           .slim-protect (everyday review only warns about these).
--migrate  also FAIL unless every line removed from AGENTS.md/CLAUDE.md (and --source files)
           reappears, in its original order, in a tracked or staged .md file.
WARN: instruction file over budget, CLAUDE.md out of sync, code growth, new .md files.
"""
import argparse, difflib, fnmatch, os, re, subprocess, sys
from pathlib import Path

KEEP = re.compile(r"<!-- slim:keep[^>]*-->.*?<!-- /slim:keep -->", re.S)
IMPORT_ONLY = re.compile(r"^\s*@AGENTS\.md\s*(\n.*)?$", re.S)
SOURCE = (".py", ".sh", ".js", ".ts", ".tsx", ".jsx", ".c", ".cc", ".cpp", ".h", ".hpp", ".cu",
          ".go", ".rs", ".java", ".m", ".lua")


def git(*args, stdin=None):
    out = subprocess.run(["git", "-c", "core.quotepath=false", *args], input=stdin,
                         capture_output=True, text=True, errors="surrogateescape")
    if out.returncode:
        sys.exit(f"git {' '.join(args)} failed: {out.stderr.strip()}")
    return out.stdout


def git_z(*args):
    """NUL-separated output (-z), safe for non-ASCII and odd path names."""
    return [t for t in git(args[0], "-z", *args[1:]).split("\0") if t]


def index_texts(paths):
    """Contents in the index (what the next commit will hold), via one cat-file call."""
    paths = [p for p in paths if "\n" not in p]  # cat-file --batch is newline-delimited
    if not paths:
        return {}
    out = subprocess.run(["git", "cat-file", "--batch"], capture_output=True,
                         input="".join(f":{p}\n" for p in paths).encode())
    data, texts, pos = out.stdout, {}, 0
    for p in paths:
        end = data.index(b"\n", pos)
        header = data[pos:end].split()
        pos = end + 1
        if len(header) == 3 and header[1] == b"blob":
            size = int(header[2])
            texts[p] = data[pos:pos + size].decode("utf-8", "replace")
            pos += size + 1
    return texts


def at_ref(ref, path):
    out = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True)
    return out.stdout.decode("utf-8", "replace") if out.returncode == 0 else None


def read(path):
    p = Path(path)
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None


def parse_protect(text):
    """Lines '<frozen|keep> <glob> [<glob> ...]  # reason'; a bare glob means keep."""
    rules = set()
    for line in (text or "").splitlines():
        words = line.split("#", 1)[0].split()
        if words:
            lv, globs = (words[0], words[1:]) if words[0] in ("frozen", "keep") else ("keep", words)
            rules |= {(lv, g) for g in globs}
    return rules


def level(path, rules):
    hits = {lv for lv, g in rules
            if fnmatch.fnmatch(path, g) or path.startswith(g.rstrip("*").rstrip("/") + "/")}
    return "frozen" if "frozen" in hits else ("keep" if hits else None)


def changes(ref):
    """(status, old, new) for every path that differs from ref in the working tree or in the index
    (a staged change hidden by a clean working tree still lands in the next commit), untracked
    files included. A type change (T, e.g. file to symlink) counts as a modification."""
    out = set()
    for cached in ([], ["--cached"]):
        tok, i = git_z("diff", *cached, "--name-status", "-M", "-C", ref), 0
        while i < len(tok):
            st = tok[i][0]
            if st in "RC":
                out.add((st, tok[i + 1], tok[i + 2]))
                i += 3
            else:
                out.add(("M" if st == "T" else st, tok[i + 1], tok[i + 1]))
                i += 2
    out |= {("U", p, p) for p in git_z("ls-files", "--others", "--exclude-standard")}
    return sorted(out)


def expanded(path, staged):
    """Text as the agent will see it, from the index (staged) or the working tree: a CLAUDE.md
    that imports AGENTS.md reads as AGENTS.md plus the rest."""
    get = (lambda q: index_texts([q]).get(q)) if staged else read
    text = get(path) or ""
    if IMPORT_ONLY.match(text):
        return (get(str(Path(path).parent / "AGENTS.md").lstrip("./")) or "") + text
    return text


def lossless(ref, sources):
    """Every non-blank line removed from a source must reappear, in order, in a .md file as staged
    in the index: what is only in the working tree would be lost at commit."""
    files = {md: [l.rstrip() for l in t.splitlines()]
             for md, t in index_texts(git_z("ls-files", "--cached", "*.md")).items()}
    problems = []
    for src in sources:
        old = at_ref(ref, src)
        if old is None:
            continue
        old_lines = [l.rstrip() for l in old.splitlines()]
        new_lines = [l.rstrip() for l in (index_texts([src]).get(src) or "").splitlines()]
        sm = difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False)
        removed = [l for tag, i1, i2, _, _ in sm.get_opcodes() if tag in ("delete", "replace")
                   for l in old_lines[i1:i2] if l.strip()]
        cursor, last = {}, None
        for line in removed:
            for f in ([last] if last else []) + [f for f in files if f != last]:
                try:
                    cursor[f] = files[f].index(line, cursor.get(f, 0)) + 1
                    last = f
                    break
                except ValueError:
                    continue
            else:
                where = "out of order" if any(line in v for v in files.values()) else "missing"
                problems.append(f"{src}: removed line {where} in tracked/staged .md: {line[:90]!r}")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ref", default="HEAD", help="baseline commit (default HEAD)")
    ap.add_argument("--slim", action="store_true", help="this change is a slimming pass")
    ap.add_argument("--migrate", action="store_true", help="instruction-file migration: check lossless move")
    ap.add_argument("--source", action="append", default=[], help="extra file moved during --migrate")
    ap.add_argument("--budget-kib", type=float, default=16)
    ap.add_argument("--warn-net", type=int, default=200, help="warn above this many net added source lines")
    a = ap.parse_args()
    os.chdir(git("rev-parse", "--show-toplevel").strip())
    fails, warns = [], []
    strict = fails if a.slim else warns

    # 1. protection, judged by the baseline's list so that weakening the list cannot hide a change
    base_rules = parse_protect(at_ref(a.ref, ".slim-protect"))
    now_rules = parse_protect(read(".slim-protect"))
    staged_rules = parse_protect(index_texts([".slim-protect"]).get(".slim-protect"))
    rules = base_rules or now_rules
    weakened = sorted(base_rules - (now_rules & staged_rules))
    if weakened:
        strict.append(f".slim-protect weakened vs {a.ref}: {weakened[:4]} (only the user decides this)")
    diffed = set(git_z("diff", "--name-only", a.ref)) | set(git_z("diff", "--cached", "--name-only", a.ref))
    for st, old, new in changes(a.ref):
        lo, ln = level(old, rules), level(new, rules)
        if st in "DR" and lo:
            fails.append(f"{lo} path {'deleted' if st == 'D' else 'renamed away'}: {old}")
        if ln == "frozen" and st in "MARCU":
            strict.append(f"frozen path {'modified' if st == 'M' else 'added or moved in'}: {new} "
                          "(code fingerprints, cache keys or resume identity may change)")

    # 2. constitution blocks survive byte-identical where the agent reads them
    for md in [p for p in git_z("ls-tree", "-r", "--name-only", a.ref) if p.endswith(".md")]:
        for block in KEEP.findall(at_ref(a.ref, md) or ""):
            views = [True] if a.migrate else [False, True]  # migration: index only; else both
            if any(block not in expanded(md, staged=v) for v in views):
                fails.append(f"slim:keep block changed or removed in {md}: {block[:70]!r}")

    # 3. lossless move of instruction files (migration only; everyday edits rewrite 'current state')
    if a.migrate:
        sources = ["AGENTS.md", "CLAUDE.md", *a.source]
        loose = git_z("diff", "--name-only", "--", "*.md") + git_z("ls-files", "--others", "--exclude-standard", "*.md")
        unstaged_sources = [p for p in loose if p in sources]
        if unstaged_sources:  # the check reads the index; an unstaged migration would pass vacuously
            fails.append(f"unstaged changes in {unstaged_sources}: git add the migration, the check reads the index")
        elif loose:
            warns.append(f"unstaged or untracked .md outside this check: {loose[:4]}")
        fails += lossless(a.ref, sources)

    # 4. budget and one source of truth for Claude and Codex
    agents, claude = read("AGENTS.md"), read("CLAUDE.md")
    if agents and len(agents.encode()) > a.budget_kib * 1024:
        warns.append(f"AGENTS.md is {len(agents.encode()) / 1024:.0f} KiB > {a.budget_kib:g} KiB "
                     "(Codex reads only ~32 KiB; Claude loads all of it every session)")
    if agents and claude and not IMPORT_ONLY.match(claude) and claude != agents:
        warns.append("CLAUDE.md neither imports AGENTS.md nor equals it: the two agents read different rules")

    # 5. growth by kind: staged + unstaged via numstat, untracked by line count
    def kind(p):
        if p.endswith((".md", ".txt", ".rst", ".tex")):
            return "docs"
        if not p.endswith(SOURCE):
            return "other"
        return "tests" if "test" in Path(p).name or p.startswith(("tests/", "test/")) else "code"
    growth = {k: [0, 0] for k in ("code", "tests", "docs", "other")}
    for line in git("diff", "--numstat", a.ref).splitlines():
        x, y, p = line.split("\t", 2)
        if x != "-":
            growth[kind(p)][0] += int(x)
            growth[kind(p)][1] += int(y)
    created, untracked = [], [n for st, _, n in changes(a.ref) if st == "U"]
    if len(untracked) > 200:
        warns.append(f"{len(untracked)} untracked, unignored files: growth below covers tracked changes only; "
                     "consider .gitignore for generated data")
        untracked = []
    for st, _, new in changes(a.ref):
        if st == "A" or new in untracked:
            created.append(new)
        if new in untracked and new not in diffed:
            try:
                growth[kind(new)][0] += sum(1 for _ in open(new, encoding="utf-8"))
            except (UnicodeDecodeError, OSError):
                pass
    new_md = [p for p in created if p.endswith(".md")
              and not any(part in ("history", "archive", "log", "logs") for part in Path(p).parts)]
    print(f"vs {a.ref}: " + ", ".join(f"{k} +{v[0]} -{v[1]}" for k, v in growth.items())
          + f"; new files {len(created)}, new .md {len(new_md)}")
    net = growth["code"][0] - growth["code"][1]
    if net > a.warn_net:
        warns.append(f"source grew by {net:+d} lines: review the diff for reuse and say in one line why the rest is needed")
    if new_md:
        warns.append(f"new .md files {new_md[:4]}: only if the user asked or it is the repo's record location")

    for w in warns:
        print("WARN", w)
    for f in fails:
        print("FAIL", f)
    print("OK" if not fails else f"{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
