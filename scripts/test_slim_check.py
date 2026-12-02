"""Self-test for slim_check.py: python3 test_slim_check.py (builds throwaway git repos)."""
import subprocess, sys, tempfile, unittest
from pathlib import Path

CHECK = Path(__file__).with_name("slim_check.py")
AGENTS = """# AGENTS
<!-- slim:keep red-lines -->
- 每次修改后必须 commit + push + 双机同步。
- 禁用解释性破折号作插入语。
<!-- /slim:keep -->
当前状态：v10 未通过测试。
### 2026-11-30 实验记录 A（长期有效：旧冻结目录一字未动）
短行
### 2026-11-29 实验记录 B，结果 +0.48
"""


class SlimCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.sh("git init -q && git config user.email t@t && git config user.name t")
        self.write("AGENTS.md", AGENTS)
        self.write("CLAUDE.md", AGENTS)
        self.write("frozen_dir/a.py", "x = 1\n")
        self.write("keep.py", "y = 1\n")
        self.write(".slim-protect", "frozen frozen_dir/**  # fingerprinted\nkeep keep.py\n")
        self.sh("git add -A && git commit -qm base")

    def tearDown(self):
        self.tmp.cleanup()

    def sh(self, cmd):
        subprocess.run(cmd, shell=True, cwd=self.root, check=True, capture_output=True)

    def write(self, path, text):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def check(self, *args):
        r = subprocess.run([sys.executable, CHECK, *args], cwd=self.root, capture_output=True, text=True)
        return r.returncode, r.stdout

    def migrate(self, history_lines=None, stage=True):
        lines = AGENTS.splitlines(True)
        moved = [l for l in lines[6:]]
        self.write("docs/history/2026-11.md", "".join(history_lines or moved))
        self.write("AGENTS.md", "".join(lines[:6]) + "History: docs/history/\n")
        self.write("CLAUDE.md", "@AGENTS.md\n")
        if stage:
            self.sh("git add -A")

    def test_verbatim_migration_passes(self):
        self.migrate()
        self.assertEqual(self.check("--migrate", "--slim")[0], 0)

    def test_unstaged_history_fails(self):
        self.migrate(stage=False)
        code, out = self.check("--migrate")
        self.assertEqual(code, 1, out)

    def test_dropped_short_line_fails(self):
        moved = AGENTS.splitlines(True)[6:]
        self.migrate([l for l in moved if l != "短行\n"])
        code, out = self.check("--migrate")
        self.assertIn("missing", out)

    def test_reordered_history_fails(self):
        moved = AGENTS.splitlines(True)[6:]
        self.migrate(moved[::-1])
        code, out = self.check("--migrate")
        self.assertIn("out of order", out)

    def test_editing_current_state_is_fine_without_migrate(self):
        self.write("AGENTS.md", AGENTS.replace("v10 未通过测试", "v10 已通过测试"))
        self.write("CLAUDE.md", AGENTS.replace("v10 未通过测试", "v10 已通过测试"))
        self.assertEqual(self.check()[0], 0)

    def test_changed_keep_block_fails(self):
        self.write("AGENTS.md", AGENTS.replace("禁用解释性破折号作插入语", "少用破折号"))
        self.assertIn("slim:keep", self.check()[1])

    def test_deleted_keep_path_fails(self):
        self.sh("git rm -q keep.py")
        self.assertIn("keep path deleted", self.check()[1])

    def test_frozen_edit_warns_in_review_and_fails_in_slim(self):
        self.write("frozen_dir/a.py", "x = 2\n")
        self.assertEqual(self.check()[0], 0)
        self.assertEqual(self.check("--slim")[0], 1)

    def test_new_untracked_file_in_frozen_dir_fails_in_slim(self):
        self.write("frozen_dir/helper.py", "z = 1\n")
        self.assertIn("added or moved in", self.check("--slim")[1])

    def test_weakened_protect_list_fails_in_slim(self):
        self.write(".slim-protect", "keep keep.py\n")
        self.write("frozen_dir/a.py", "x = 3\n")
        code, out = self.check("--slim")
        self.assertIn("weakened", out)
        self.assertIn("frozen path modified", out)  # still judged by the baseline list

    def test_chinese_path_deletion_fails(self):
        self.write("研究总体思路.md", "总纲\n")
        self.write(".slim-protect", "frozen frozen_dir/**\nkeep keep.py 研究总体思路.md\n")
        self.sh("git add -A && git commit -qm zh && git rm -q 研究总体思路.md")
        self.assertIn("keep path deleted: 研究总体思路.md", self.check()[1])

    def test_staged_deletion_of_doc_with_keep_block_fails(self):
        self.write("docs/WRITING_RULES.md", "<!-- slim:keep w -->\n禁用 e.g.\n<!-- /slim:keep -->\n")
        self.sh("git add -A && git commit -qm w && git rm -q docs/WRITING_RULES.md")
        self.assertIn("slim:keep block changed or removed in docs/WRITING_RULES.md", self.check()[1])

    def test_history_only_in_working_tree_fails_migration(self):
        self.write("docs/history/2026-11.md", "旧\n")
        self.sh("git add -A && git commit -qm h")
        self.migrate()                       # stages everything
        moved = "".join(AGENTS.splitlines(True)[6:])
        self.sh("git reset -q docs/history/2026-11.md")  # history edit no longer staged
        self.write("docs/history/2026-11.md", "旧\n" + moved)
        self.assertIn("missing", self.check("--migrate")[1])

    def test_frozen_file_replaced_by_symlink_fails_in_slim(self):
        self.sh("rm frozen_dir/a.py && ln -s ../keep.py frozen_dir/a.py")
        self.assertIn("frozen path modified", self.check("--slim")[1])

    def test_staged_violation_hidden_by_clean_worktree_fails(self):
        self.write("frozen_dir/a.py", "x = 9\n")
        self.write(".slim-protect", "keep keep.py\n")
        self.sh("git add -A")
        self.write("frozen_dir/a.py", "x = 1\n")  # working tree back to the baseline,
        self.write(".slim-protect", "frozen frozen_dir/**  # fingerprinted\nkeep keep.py\n")  # index still violates
        self.sh("git diff --quiet HEAD -- frozen_dir .slim-protect")  # proves the worktree is clean
        out = self.check("--slim")[1]
        self.assertIn("frozen path modified", out)
        self.assertIn("weakened", out)

    def test_keep_doc_removed_from_index_but_left_on_disk_fails(self):
        self.write("docs/WRITING_RULES.md", "<!-- slim:keep w -->\n禁用 e.g.\n<!-- /slim:keep -->\n")
        self.sh("git add -A && git commit -qm w && git rm -q --cached docs/WRITING_RULES.md")
        self.assertIn("slim:keep block changed or removed", self.check()[1])

    def test_unrelated_untracked_md_does_not_block_migration(self):
        self.migrate()
        self.write("notes/someone_elses_draft.md", "草稿\n")  # another session's file, not staged
        code, out = self.check("--migrate", "--slim")
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main(verbosity=1)
