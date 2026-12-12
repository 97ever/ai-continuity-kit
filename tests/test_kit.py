import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]
POWERSHELL = shutil.which("pwsh") or shutil.which("powershell")
BASH = shutil.which("bash")
if os.name == "nt":
    # System32/bash.exe launches WSL and cannot consume native Git paths.
    git_bin = Path(shutil.which("git")).resolve()
    git_bash = git_bin.parents[1] / "bin" / "bash.exe"
    if git_bash.is_file():
        BASH = str(git_bash)
TASK = ".ai/handoff/VERIFY_TASK.md"
ORIGIN = "https://example.invalid/tools/demo.git"
GATE = ["--kind", "change", "--reason", "Core logic changed", "--task", "Review counter",
        "--changed", "Tokenization", "--accept", "Empty input gives zero",
        "--accept", "Whitespace splits words", "--scope", "Run the example tests"]
DECIDE = ["--title", "Boundaries", "--decision", "Split on whitespace", "--reason",
          "Uniform input", "--impact", "Keep punctuation", "--source", "Design review"]


def execute(*cmd, cwd=None, ok=True):
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, encoding="utf-8", timeout=45)
    if (result.returncode == 0) != ok or "Traceback" in result.stderr:
        raise AssertionError((cmd, result.returncode, result.stdout, result.stderr))
    return result.stdout if ok else result.stderr


class KitTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "demo project"
        self.root.mkdir()
        self.ai = self.root / ".ai"
        self.task = self.root / TASK

    def kit(self, command, *args, root=None, ok=True):
        return execute(sys.executable, "-I", KIT / "kit.py", command, root or self.root,
                       *args, cwd=self.base, ok=ok)

    def git(self, *args):
        return execute("git", *args, cwd=self.root).strip()

    def setup_git(self, remote=True):
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgSign", "false")
        if remote:
            self.git("remote", "add", "origin", ORIGIN)
        self.kit("init")
        self.commit()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-m", "Snapshot")
        return self.git("rev-parse", "HEAD")

    def test_init_preserves_data_and_repairs_missing_template(self):
        entry = self.root / "AGENTS.md"
        entry.write_bytes(b"custom\r\n")
        self.kit("init")
        self.assertEqual({p.name for p in self.ai.iterdir()},
                         {"CONTEXT.md", "DECISIONS.md", "CURRENT_STATE.md", "NEXT.md"})
        for p in self.ai.iterdir():
            p.write_bytes(b"user text\r\n")
        (self.ai / "NEXT.md").unlink()
        self.kit("init")
        self.assertEqual(entry.read_bytes(), b"custom\r\n")
        self.assertTrue((self.ai / "NEXT.md").read_text().startswith("# Next"))
        for p in self.ai.iterdir():
            if p.name != "NEXT.md":
                self.assertEqual(p.read_bytes(), b"user text\r\n")

    def test_decisions(self):
        self.kit("init")
        self.kit("decide", *DECIDE)
        file = self.ai / "DECISIONS.md"
        first = file.read_text(encoding="utf-8").replace("PROPOSED", "ACCEPTED")
        file.write_text(first, encoding="utf-8")
        self.kit("decide", *DECIDE)
        content = self.kit("read")
        self.assertIn(first, content)
        self.assertIn("D-002", content)
        self.assertEqual(content.count("Status: PROPOSED"), 1)
        file.write_text("## D-010 - broken\n")
        self.kit("decide", *DECIDE, ok=False)

    def test_two_sessions_via_git(self):
        shutil.copytree(KIT / "examples/wordcount", self.root, dirs_exist_ok=True)
        self.setup_git()
        self.kit("decide", *DECIDE)
        self.assertEqual(execute(sys.executable, "count.py", "one two", cwd=self.root).strip(), "2")
        self.kit("handoff", "--done", "Added counter", "--evidence", "Two words gave 2",
                 "--environment", "Python", "--blockers", "Review pending", "--next",
                 "Test café 世界")
        sha = self.commit()
        other = self.base / "session-b"
        self.git("clone", "--no-local", str(self.root), str(other))
        self.assertEqual(execute("git", "rev-parse", "HEAD", cwd=other).strip(), sha)
        content = self.kit("read", root=other)
        for text in ("D-001", "Added counter", "Two words gave 2", "Test café 世界",
                     "Independent verification pending."):
            self.assertIn(text, content)
        self.assertEqual(execute(sys.executable, "count.py", "café 世界", cwd=other).strip(), "2")

    def test_required_and_no_self_approval(self):
        self.setup_git()
        sha = self.git("rev-parse", "HEAD")
        output = self.kit("gate", *GATE)
        self.assertIn("CHECK: REQUIRED", output)
        self.assertIn("Independent verification pending.", output)
        task = self.task.read_text(encoding="utf-8")
        for text in ("Commit: " + sha, "Branch: main", "Repository: " + ORIGIN,
                     "Generated At:", "## Task", "## Why Independent", "## What Changed",
                     "## Acceptance Criteria", "## Verification Scope", "## Safety / Restrictions",
                     "## Expected Result", "- Empty input", "- Whitespace", "PASS / FAIL / BLOCKED"):
            self.assertIn(text, task)
        self.assertNotRegex(task, r"(?m)^VERIFICATION RESULT: PASS\s*$")
        self.commit()
        self.kit("gate", *GATE, ok=False)
        self.kit("gate", *GATE, "--pass", ok=False)
        self.assertEqual(self.task.read_text(encoding="utf-8"), task)
        self.kit("gate", *GATE, "--replace-task")
        self.assertIn(self.git("rev-parse", "HEAD"), self.task.read_text())

    def test_classification(self):
        self.setup_git()
        for kind, label in (("editorial", "OPTIONAL"), ("discussion", "NOT NEEDED")):
            out = self.kit("gate", "--kind", kind, "--reason", "No behavior change")
            self.assertIn("CHECK: " + label, out)
            self.assertFalse(self.task.exists())
        self.kit("gate", "--kind", "editorial", "--request", *GATE[2:])
        self.assertIn("Classification: OPTIONAL", self.task.read_text())

    def test_refuse_dirty_detached_or_incomplete(self):
        self.setup_git()
        self.kit("gate", *GATE[:-2], ok=False)
        self.kit("gate", *GATE, "--scope", "  ", ok=False)
        (self.root / "new").touch()
        self.kit("gate", *GATE, ok=False)
        self.commit()
        self.git("checkout", "--detach")
        self.kit("gate", *GATE, ok=False)
        self.assertFalse(self.task.exists())

    def test_remote_safety(self):
        self.setup_git(remote=False)
        self.kit("gate", *GATE, ok=False)
        for remote in ("https://user:example@example.invalid/a/b", ORIGIN + "?q=test",
                       "file:///tmp/demo", "https://example.invalid/a/b#fragment"):
            self.git("remote", "add", "origin", remote)
            self.assertNotIn(remote, self.kit("gate", *GATE, ok=False))
            self.git("remote", "remove", "origin")
        self.assertFalse(self.task.exists())

    def test_ignored_task(self):
        self.setup_git()
        (self.root / ".gitignore").write_text(".ai/handoff/\n")
        self.commit()
        self.assertIn("ignored", self.kit("gate", *GATE, ok=False))
        self.assertFalse(self.task.exists())

    def test_remote_dot_segments(self):
        self.setup_git()
        for prefix in ("https://example.invalid/", "git@localhost:"):
            for path in ("./repo", "../repo", "org/./repo", "org/../repo", "org/.", "org/.."):
                with self.subTest(prefix=prefix, path=path):
                    self.git("remote", "set-url", "origin", prefix + path)
                    try:
                        error = self.kit("gate", *GATE, ok=False)
                        self.assertIn("origin", error)
                        self.assertFalse(self.task.exists())
                    finally:
                        self.task.unlink(missing_ok=True)
        self.git("remote", "set-url", "origin", "git@localhost:org.dev/.demo.git")
        self.kit("gate", *GATE)
        self.assertIn("org.dev/.demo.git", self.task.read_text())

    @unittest.skipUnless(BASH and POWERSHELL, "Both shells required")
    def test_exact_commit_field(self):
        self.setup_git()
        self.task.parent.mkdir()
        runners = ([BASH, (KIT / "inspect-task.sh").as_posix()],
                   [POWERSHELL, "-NoProfile", "-File", KIT / "inspect-task.ps1"])
        for suffix in (":suffix", ":", ": extra:fields", " extra", " ", "\nCommit:", "\nCommit: bad", ""):
            sha = self.git("rev-parse", "HEAD")
            self.task.write_bytes(f"Commit: {sha}{suffix}\n".encode())
            self.commit()
            for runner in runners:
                with self.subTest(shell=runner[0], suffix=suffix):
                    execute(*runner, cwd=self.root, ok=not suffix)

    @unittest.skipUnless(POWERSHELL, "PowerShell unavailable")
    def test_powershell_arguments(self):
        self.setup_git()
        self.kit("gate", *GATE)
        delivery = self.commit()
        for shell in filter(None, (shutil.which("pwsh"), shutil.which("powershell"))):
            runner = [shell, "-NoProfile", "-File", KIT / "inspect-task.ps1"]
            for args in (["-Unknown"], ["HEAD", "-Unknown"], ["--all"], ["HEAD", "extra"]):
                with self.subTest(shell=shell, args=args):
                    execute(*runner, *args, cwd=self.root, ok=False)
            for args in (["HEAD"], ["-Ref", delivery]):
                self.assertIn(delivery, execute(*runner, *args, cwd=self.root))

    @unittest.skipUnless(POWERSHELL, "PowerShell unavailable")
    def test_powershell_delivery(self):
        self.setup_git()
        self.kit("gate", *GATE)
        delivery = self.commit()
        runner = [POWERSHELL, "-NoProfile", "-File", KIT / "inspect-task.ps1"]
        self.assertIn(delivery, execute(*runner, cwd=self.root))
        (self.root / "unrelated").touch()
        self.commit()
        execute(*runner, cwd=self.root, ok=False)

    def test_bad_inputs(self):
        self.kit("read", ok=False)
        self.kit("init", root=self.root / "missing", ok=False)
        self.kit("init", root=self.root / "..", ok=False)
        self.kit("init", root=self.root.anchor, ok=False)
        self.kit("init")
        self.kit("decide", *DECIDE, "--title", "line\nStatus: ACCEPTED", ok=False)
        self.kit("decide", *DECIDE, "--title", "x" * 2049, ok=False)
        self.kit("gate", *GATE, ok=False)
        (self.ai / "CONTEXT.md").unlink()
        self.kit("read", ok=False)

    def test_hardlink(self):
        self.kit("init")
        outside = self.base / "outside"
        os.link(self.ai / "DECISIONS.md", outside)
        before = outside.read_bytes()
        self.kit("decide", *DECIDE, ok=False)
        self.assertEqual(before, outside.read_bytes())

    def test_linked_directory(self):
        outside = self.base / "outside"
        outside.mkdir()
        if os.name == "nt":
            execute("cmd.exe", "/d", "/c", "mklink", "/J", self.ai, outside)
        else:
            self.ai.symlink_to(outside, target_is_directory=True)
        self.kit("init", ok=False)
        self.assertFalse(list(outside.iterdir()))

    @unittest.skipUnless(BASH, "Bash unavailable")
    def test_inspect_committed_task(self):
        self.setup_git()
        self.kit("gate", *GATE)
        delivery = self.commit()
        runner = [BASH, (KIT / "inspect-task.sh").as_posix()]
        self.assertIn(delivery, execute(*runner, cwd=self.root))
        self.task.write_text("Commit: bad\n")
        self.commit()
        execute(*runner, cwd=self.root, ok=False)
        self.assertIn(delivery, execute(*runner, delivery, cwd=self.root))
