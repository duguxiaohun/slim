---
name: slim
description: Audit and shrink a repository's instruction files (AGENTS.md/CLAUDE.md), docs and code without losing a rule or breaking a workflow, and self-review a diff for bloat. Use when the user says slim, 减重, 精简, 瘦身, bloat, too much code or md, clean up AGENTS.md/CLAUDE.md, or when a change grew the repo a lot. Modes - audit (default, read-only), docs, code, diff, evolve (improve this skill from its lessons).
---

# slim  (version 1.2, 2026-12-02)

Goal: less for the next agent to read, with every rule and every working path kept. Line count is
not the goal. Finding nothing safe to cut is a valid result.
Method adapted from ponytail (DietrichGebert, MIT) and reclaim-code-entropy (Yevanchen, MIT).
Checker: `python3 <this-skill-dir>/scripts/slim_check.py --help` (self-test: `scripts/test_slim_check.py`).
This directory is a clone of github.com/duguxiaohun/slim; `LESSONS.md` holds what past runs taught.

## Never cut

- `<!-- slim:keep -->` blocks: commit/push/two-machine sync rules, writing rules, data protection.
  Copy them verbatim; the checker fails if one byte changes.
- Paths in `.slim-protect` (repo root; lines `frozen|keep <glob>...  # reason`):
  `keep` = may be edited, never deleted or renamed; `frozen` = a slimming pass changes no byte,
  adds no file, formats nothing (the user's own feature work may still edit it). Globs are fnmatch,
  so `*` also crosses `/`. Only the user edits this list.
- Anything still referenced: imports, `python -m` launchers, `run.sh` dispatch, data files read by
  path, JSON/YAML defaults, registries, docs and logs that cite a script as evidence.
  A docstring saying "isolated from X" is not evidence; grep for X.
- Script-written records (result ledgers, RESULTS.md registers, preregistrations): data, not prose.
- Old pipelines kept until the user retires them; a new pipeline passing its tests unfreezes nothing.

## When, and how often

- Never on a fixed clock. Run `audit` (read-only, cheap) when `slim_check.py` warns at the end of a
  task (instruction file over budget, large source growth), after roughly ten substantive tasks or at
  the end of a phase (paper version, experiment stage), or when the user asks. Apply only findings
  worth it: about 4 KiB less always-loaded text, a whole duplicate or obsolete concept, a rule that
  misleads, or roughly 50 fewer source lines. No rewording for its own sake.
- Git is the ledger: slimming commits start with `slim(docs):` / `slim(code):` and name their scope;
  reverts start with `slim-revert:` and the reason. Before proposing a candidate run
  `git log --format='%h %ad %s' --date=short --grep='^slim' -- <path>`: an area already slimmed is
  left alone unless new non-slim commits grew it again or there is new evidence; a reverted
  candidate is not retried without new evidence.
- Bottom line: run the same tests and verify commands before and after each batch. Anything that
  passed before and fails after reverts the whole batch (no fixing forward); a cleanup that breaks
  something is worse than no cleanup.

## Roles: at least two agents, ideally two models

- Worker changes files on a branch. Auditor is a separate, fresh session (no shared context with
  the worker), read-only, ideally a different model. The auditor gets the diff, the baseline ref and
  the code, not the worker's summary; reruns `slim_check.py` and the tests itself; checks every
  deletion's references; can veto. Nothing merges or pushes without the auditor's sign-off; an
  instruction-file migration needs two auditors (different models) unless the user reviews it.
- Both stay independent: neither accepts the other's claim without checking it against the code,
  a test or a grep. Disagreements are settled by evidence; what evidence cannot settle goes to the user.
- Stop rule: one full audit per auditor, then at most two re-checks. A re-check reads only its earlier
  findings and the diff since, and blocks only on a lost or distorted rule, a wrong command or fact,
  a red-line or secret leak, or a regression the fix caused; wording and nice-to-haves never block.
  Diverging old rules, or a finding the worker disputes with evidence, go to the user at once. Still
  unsigned after the second re-check: stop editing, give the user the open items with both sides'
  evidence. Add no scope after the first audit unless the user asks.
- Models, unless the user names others: Carbon = Gemini 4 Carbon medium; Neon = Gemini 4 Neon high;
  Astra = GPT-6.2 Astra at reasoning high (Claude Opus 5.5 high only when asked, to save quota).
  By default Neon works and Astra or Carbon audits; an instruction-file migration gets both Astra
  and Carbon as auditors. If quota is short, two fresh Neon/Carbon sessions (one read-only), or
  `/swarm` with a verifier. How to invoke each: `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`.

## Start (every mode)

1. Read the repo's AGENTS.md and CLAUDE.md in full, and `.slim-protect`.
2. `git status`, `git log -3`; in a two-machine repo the same on the other machine.
   Do not start while another agent has uncommitted work in, or is appending to, the same files.
3. `slim_check.py` for the baseline. Find self-fingerprinting code, which must be `frozen`:
   `git grep -nE 'r?glob\(.\*\.py.\)' -- '*.py'`, then read each hit and every sha256 / binding /
   manifest / identity function: list every directory and file it hashes, including explicitly named
   shared modules (changing them changes resume identity, cache keys, closed-loop registration).

## audit (default, changes nothing)

At most 15 findings, most costly first, each with evidence (path, bytes, who reads or calls it):
instruction files (size, share of dated history, whether Codex's ~32 KiB window holds the rules,
whether CLAUDE.md and AGENTS.md agree); duplicated or contradicting docs; process reports; code that
duplicates, is superseded, or exposes unused options. `vulture --min-confidence 80`,
`ruff check --select F401,F841` and `npx jscpd` only propose candidates, and only outside frozen paths.
End with the proposed order of work, a draft `.slim-protect`, and what you did not read.

## docs (instruction files)

Target: `AGENTS.md` <= 16 KiB (Codex reads ~32 KiB, Antigravity 24 KB per rule file), in order:
1. constitution in `slim:keep` blocks, verbatim, including the hard writing bans;
2. current state, 10-20 lines, rewritten in place, never appended;
3. entry points, commands and the verify command for each protected area;
4. rules still in force, each once, with the date set; protected paths in one line each;
5. topic index with triggers: "before editing paper/, read docs/WRITING_RULES.md in full".
`CLAUDE.md`: the line `@AGENTS.md` (Claude Code expands it; Codex reads AGENTS.md). If the repo's
own rule demands two byte-identical copies, that rule changes only with the user's consent.
Scoped rules go to topic docs listed in step 5, not to subdirectory AGENTS.md files (Codex at the
root never reads them; frozen directories must not gain files). History: dated entries move verbatim
to the repo's log directory or `docs/history/YYYY-MM.md`, tracked; new dated notes go there.

Procedure (one agent, one migration branch, from a commit identical on both machines):
1. Commit `.slim-protect` first. If AGENTS.md and CLAUDE.md have diverged, merge their unique
   paragraphs into AGENTS.md before anything else.
2. Move: cut the dated entries verbatim into history files, `git add`, then
   `slim_check.py --migrate --slim --ref <baseline>` must print OK. Commit this step alone.
3. Map: a table with one row per paragraph of the old AGENTS.md and CLAUDE.md (not only those with
   必须/禁止/长期有效): record only, rule in force (new location), or superseded (by which date).
4. Write the new AGENTS.md from the table, keeping the user's own wording for rules they wrote.
   Re-run the checker.
5. Probe: fresh Codex and fresh Claude sessions at the root, on both machines, quote the
   commit/push/sync rule and the writing bans without opening files.
6. Both auditors sign off within the stop rule (or the user decides); merge, push, pull, compare ids.

## code

One candidate at a time, outside frozen paths, with proof:
grep the symbol, path, module and config key across the whole tree (shell, YAML/JSON, docs, logs);
state what capability the deletion gives up; prefer reuse or merging near-copies over new layers;
run the repo's tests before and after and compare with the baseline result (a test that was
already red does not block, a test that turns red reverts the batch); one commit per batch.
Batches run `slim_check.py --slim --ref <batch base>`.

## diff (before finishing any task)

`slim_check.py --ref <task base>`, then reread the diff and remove: code "for later", a second
implementation of something that exists, pass-through wrappers, defensive branches in trusted code,
commented-out or `_v2` copies, new .md files nobody asked for. A frozen-path warning is fine only if
the user asked for that change; then run that area's verify command. If source still grew more than
~200 lines, say in one line why.

## Learn (end of every docs or code run)

Append to `LESSONS.md` here only what should change the next run: a checker miss or false alarm, a
rule that nearly got lost, a regression and its revert, a protection gap, a step that cost much for
little. 2-5 lines under `## Open`: date, kind of repo (no private names, paths or hosts), what
happened, evidence, suggested change. Routine runs add nothing. Then `git pull --rebase`, commit,
push this skill repo.

## evolve (only when the user asks)

1. Carbon medium, Neon high and Astra 6.2 high, each in a fresh session, read this file, the
   scripts, the open lessons and the skill repo's log, and propose changes independently, each tied
   to a lesson or other evidence.
2. Each reviews the others' proposals with reasons; adopt what at least two support and evidence backs.
3. Every checker change ships with a test that fails without it; the self-test must pass.
4. This file stays under 150 lines: over budget, a new rule replaces or merges an old one.
5. Move absorbed lessons under `## Absorbed`, bump the version; commit, push, pull everywhere.

## Report

In the chat, not in a new file: what moved or was cut (bytes, lines), what was kept and why, the
checker output, tests run, audit rounds used, what was not checked.
