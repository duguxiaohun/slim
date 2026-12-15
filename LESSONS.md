# Lessons

What past runs taught. Agents append under `## Open` after a docs or code run when something should
change the next run (see SKILL.md, "Learn"). `evolve` turns open entries into skill changes and moves
them under `## Absorbed`. Entry: `### YYYY-MM-DD title`, then 2-5 lines: repo kind, what happened,
evidence, suggested change. No private repo names, paths or host names.

## Open

### 2026-12-02 The worker's first draft lost ~25 rules; the two auditors found different ones
Research repo, 411 KB AGENTS.md -> 15.5 KB. The worker (one pass over the whole file) dropped many
rules buried in dated entries and overstated two results (widened a "no effect" claim from one line
of work to all; removed a "main scenario and noise only" qualifier). Auditor A and auditor B each
found items the other missed; three audit rounds to sign-off. Suggest: worker brief demands, per
kept rule, the source line and a verbatim fragment; never skip the second auditor.

### 2026-12-02 A topic doc absorbs what the root cannot hold
Domain rules (method constraints, gates, experiment lessons, paused-line decisions) did not fit in
16 KiB. A topic doc read on a trigger ("before changing <dirs> or designing experiments"), each rule
citing its old line, kept the root at 15.5 KB. Fresh Codex and Claude sessions then quoted the
push rule, writing bans, history location and trigger correctly without opening files.

### 2026-12-02 Whitelist .gitignore swallowed .slim-protect
Research repo with an allow-list .gitignore (`*` ignored, extensions re-included): `.slim-protect` was
ignored, so the protection list would never reach the baseline commit. Fixed by hand with
`!/.slim-protect`. Suggest: checker warns when `.slim-protect` exists but is ignored or untracked.

### 2026-12-02 --migrate failed on another session's untracked draft, and could pass vacuously
The "no unstaged/untracked .md" rule failed a correct migration because of an unrelated untracked
file; relaxed to a warning, it then passed when nothing was staged at all. Now: unstaged changes in
the migrated instruction files fail, other loose .md only warn (test added).

### 2026-12-02 Worker size estimates are not measurements
The worker model reported its new AGENTS.md as ~12.5 KB; `wc -c` gave 20,037 bytes. Three trimming
passes were needed to reach 16,381. Suggest: the worker brief asks for `wc -c` output, not estimates.

### 2026-12-02 Read-only agent sessions need a broad read-only command list
Antigravity headless runs abort on the first denied command (`git -C <dir> ...`, pipes through `tr`,
`echo`). Allow-list read-only tools explicitly, keep write-capable ones (`sort -o`, `awk`, `uniq`)
out, run sandboxed, and verify `git status` of the repos afterwards.

### 2026-12-15 Code pass on an uncommitted tree: synthetic baseline skews the checker's counts
Research code tree whose recent work was never committed. Baseline = a commit object of the whole
working tree (temporary index + commit-tree, stored under refs/slim/, branch untouched). The pass was
correct (+14 / -696 by `git diff` of a temp index against that ref), but slim_check.py reported
"code +3 -6820, new files 101": it diffs tracked files only, so files untracked in HEAD look deleted.
Suggest: the checker diffs a temporary index built with `git add -A` when the ref is not an ancestor
of HEAD, or warns that counts are unreliable. Also: dumping the protected path's outputs at full
precision before/after (bit-identity) gave the auditor a test it could rerun.

## Absorbed (version 1.1, 2026-12-02: user request after a long audit loop)

### 2026-12-02 Audit rounds kept finding new items
Research repo migration: one auditor needed four rounds, the other two. Later rounds raised items the
earlier ones had not, items created by the previous fix (byte-budget squeezes, a command shortened
until it no longer ran), and items from scope the worker added mid-audit (fixing subdirectory READMEs).
A diverging pair of old rules bounced between worker and auditor until the user decided in one answer.
-> stop rule: one full audit plus two re-checks per auditor, re-checks block only on lost rules, wrong
facts or commands, red lines, or fix regressions; disputes and diverging rules go to the user at once;
no scope added after the first audit.

## Absorbed (version 1, 2026-12-02: design session, Opus 5.5 + GPT-6.2 Astra + Gemini 4 Neon)

### 2026-12-02 Agents do not read long instruction files to the end
Codex CLI 0.172 read only the first ~32 KiB of AGENTS.md (probe: token at the end of a 54 KB file not
visible); Antigravity caps each rule file at 24,000 bytes; Claude Code loads the whole root file every
session. Two research repos had 0.4 MB and 1.1 MB AGENTS.md, core rules past byte 300k and 989k.
-> 16 KiB budget, rules first, dated history moved out verbatim.

### 2026-12-02 Two instruction copies drift
A repo that kept AGENTS.md and CLAUDE.md by copying had diverged headings and sections.
-> CLAUDE.md is the single line `@AGENTS.md` (Claude Code's documented pattern).

### 2026-12-02 "Unused" research code is fingerprinted
30 non-test files hashed whole directories (`glob('*.py')` + sha256) for resume identity, cache keys
and closed-loop registration; one resume binding also hashed five explicitly named shared modules.
A docstring claimed a new package was "completely isolated" from a frozen one it imports.
-> `frozen` level; read every sha256/binding/manifest function; grep, never trust docstrings.

### 2026-12-02 "Frozen" directories were edited weekly
A directory documented as frozen had 242 commits in a month (new baselines, closed-loop entry points).
-> frozen binds slimming passes only; the user's own feature work may edit and gets a warning.

### 2026-12-02 Checker holes found by the auditors
Staged violations hidden by a clean working tree; staged deletion of a whole doc with keep blocks;
non-ASCII paths quoted by git; lossless check reading the working tree instead of the index.
-> check worktree and index, scan keep blocks from the baseline tree, `-z` and core.quotepath=false,
`--migrate` reads the index and refuses unstaged .md. Each fix has a test; a mutant that checks only
the worktree fails the new test.
