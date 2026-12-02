# Lessons

What past runs taught. Agents append under `## Open` after a docs or code run when something should
change the next run (see SKILL.md, "Learn"). `evolve` turns open entries into skill changes and moves
them under `## Absorbed`. Entry: `### YYYY-MM-DD title`, then 2-5 lines: repo kind, what happened,
evidence, suggested change. No private repo names, paths or host names.

## Open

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
