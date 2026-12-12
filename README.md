# AI Continuity Kit

Carry a coding task from one session to the next with four Markdown files.
Give a separate reviewer a testable request tied to an exact Git commit.
No account, model API, server or background process is needed to run the CLI.

Developed and maintained by **Creative LD** under the [MIT License](LICENSE).

## Get v1.0.0

Use Python 3.10+ and Git 2.31+ on PATH. The kit uses the Python standard
library and needs no third-party Python packages. Clone the release into
its own directory alongside the projects you want to document.

```sh
git clone --branch v1.0.0 https://github.com/97ever/ai-continuity-kit.git
cd ai-continuity-kit
python -I kit.py --help
```

For an existing project, run `python -I kit.py init "/absolute/path/to/project"`
from the kit root. On Windows, supply the full path to your project instead.
Review the generated files before committing them. To try the whole workflow
without touching an existing project, follow the example below.

## Quick start

Begin in the kit root (`ai-continuity-kit`).
If you renamed the checkout, adjust the directory name in the commands.
No package installation is needed. Replace `python` with `python3` if needed.
On Windows you can replace `python -I kit.py` with `.\kit.ps1` (requires
`python` on PATH). In Bash you can use `bash kit.sh`.

### 1. Start with a disposable project

Use a fresh sibling directory named word-demo. The following commands work
in PowerShell and Bash. The example origin is a placeholder. Nothing here
pushes to a remote. Git needs a configured author for local commits.

```sh
python -c "import shutil; shutil.copytree('examples/wordcount', '../word-demo')"
git -C ../word-demo init -b main
git -C ../word-demo remote add origin https://example.invalid/tools/word-demo.git
cd ../word-demo
python -I ../ai-continuity-kit/kit.py init .
python -I ../ai-continuity-kit/kit.py init .
cd ../ai-continuity-kit
python ../word-demo/count.py "red blue"
python ../word-demo/test_count.py
git -C ../word-demo add AGENTS.md .ai .gitignore README.md count.py test_count.py
git -C ../word-demo commit -m "Add counter and project context"
```

The counter prints 2. Repeating init keeps existing files byte-for-byte.
For an existing project use its root instead of the demo directory. Fill
in `.ai/CONTEXT.md` with purpose, limits and commands. If you already have
`AGENTS.md`, merge the relevant [instructions](templates/AGENTS.md)
manually. Paths with spaces need quotes. Use absolute paths for siblings
because the CLI rejects parent traversal.

### 2. Hand over a session

Start in the **kit root**, where step 1 ended. The first command switches
to the **demo root**. Stay there for the rest of steps 2 and 3.

```sh
cd ../word-demo
python -I ../ai-continuity-kit/kit.py decide . --title Boundaries --decision "Split on whitespace" --reason "Predictable counts" --impact "Keep punctuation" --source "Design proposal"
python -I ../ai-continuity-kit/kit.py handoff . --done "Added word counter" --evidence "Two words returned 2" --environment "Python 3" --blockers "Review pending" --next "Check Unicode spacing"
git add .ai
git commit -m "Document counter behavior and next check"
```

Start a fresh session in the demo root. For Codex, ask it to read
`AGENTS.md`, compare the saved base commit to HEAD and run only the agreed
next check. You can reproduce the workflow directly.

```sh
python -I ../ai-continuity-kit/kit.py read .
git status --short
python count.py "café 世界"
```

The result should be 2. No conversation history is needed.

| Project file | What survives |
| --- | --- |
| .ai/CONTEXT.md | Stable purpose, scope and constraints |
| .ai/DECISIONS.md | Sequential proposals with source, reason and impact |
| .ai/CURRENT_STATE.md | Completed work, author evidence, runtime, branch, base commit, deployment, blockers and date |
| .ai/NEXT.md | The immediate next action |

This checkout uses the same four files to maintain the kit itself.
`init` creates missing context files and a root `AGENTS.md`. Only a review
request adds `.ai/handoff/VERIFY_TASK.md`. It points to the implementation
under review. Git history preserves earlier requests.

Only the owner should change a proposal to ACCEPTED after confirmation.
Preserve old records when marking them SUPERSEDED and link the replacement.
`handoff` replaces the two current snapshots. Commit existing edits first,
review the diff and commit both files together. The saved base is HEAD
at the time of writing. It predates the snapshot commit. Keep independent
evidence in a separate reviewed record pinned to its own SHA.

### 3. Ask for independent review

Choose the highest applicable risk. Stricter repository rules take priority.

| --kind | Classification | Behavior |
| --- | --- | --- |
| change | REQUIRED | Features, fixes, architecture, security, automation and tests generate a request |
| editorial | OPTIONAL | Low-risk wording only. Add --request to generate a request |
| discussion | NOT NEEDED | No project changes. No task written |

The caller chooses the category. Skipping generation leaves prior tasks
unchanged. The CLI cannot close a review. Use a clean, committed Git root
on a named branch with a credential-free HTTPS or git@host:group/repo origin.
Repeat --changed, --accept and --scope for multiple bullets.

```sh
python -I ../ai-continuity-kit/kit.py gate . --kind change --reason "New behavior" --task "Verify word counting" --changed "Added count.py" --accept "Empty input yields zero" --accept "Two Unicode words yield two" --scope "Run python test_count.py and probe extra whitespace"
git add .ai/handoff/VERIFY_TASK.md
git commit -m "Request independent review of the counter"
```

Inspect the task-only commit **from the demo root** using either
`bash ../ai-continuity-kit/inspect-task.sh HEAD` or
`../ai-continuity-kit/inspect-task.ps1 HEAD`. Both check the Git objects,
target SHA, first parent and changed path. A valid envelope is only a
delivery check. In real use, push to the authorized remote and confirm
the remote branch and task blob. To replace a committed request, review
its disposition before specifying --replace-task.

A different reviewer should examine the task, check out the implementation
SHA in a clean environment, run the checks and report evidence with
PASS, FAIL or BLOCKED. Keep **Independent verification pending.** until
that evidence is reviewed. CI, a local test run and the task itself cannot
grant approval. Release decisions stay with the owner.

## Testing and limitations

From the **kit root**, run `python -m unittest discover -s tests -v` and
`python examples/wordcount/test_count.py`. The suite uses temporary local
repositories. Bash and PowerShell inspection tests skip if their shells
are absent. See [security boundaries](SECURITY.md).

Windows PowerShell, PowerShell 7 and Git Bash were exercised on Windows.
The CI matrix covers Windows and Ubuntu with Python 3.10 and 3.13.
macOS has not been tested. Agents interact through plain files. No
agent-specific integration is required or certified.

Pass only one revision to the Bash inspector. It ignores extra positional
arguments. PowerShell rejects them. Both inspectors validate the task
against the delivery commit's first parent. Neither authenticates a reviewer.

## License

Copyright (c) 2026 Wong Lin Fung. See the [MIT License](LICENSE) for terms.
