# slim

An agent skill for Claude Code, Codex and Antigravity that keeps a repository small enough for coding
agents to read: it audits and moves dated history out of AGENTS.md/CLAUDE.md, removes code and docs
only with evidence, and refuses changes that would lose a rule or break a protected path.

- `SKILL.md`: the skill (modes: audit, docs, code, diff, evolve).
- `scripts/slim_check.py`: mechanical guard against a baseline commit; `scripts/test_slim_check.py`.
- `LESSONS.md`: what past runs taught; `evolve` folds it back into the skill.

Install by cloning into the agent's skill directory, for example
`git clone git@github.com:duguxiaohun/slim.git ~/.claude/skills/slim` or `~/.codex/skills/slim`.
Update with `git pull`.

Method adapted from ponytail (DietrichGebert, MIT) and reclaim-code-entropy (Yevanchen, MIT).
