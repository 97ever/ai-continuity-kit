# Independent Verify Task

Project: ai-continuity-kit
Repository: https://github.com/97ever/ai-continuity-kit.git
Branch: main
Commit: 56c74c440a9ba2ccfeb690758dfac6005fb09b94
Generated At: 2026-12-12T12:41:30Z
Classification: REQUIRED

## Task

Independently evaluate the V1.0 candidate from a fresh context. Return evidence for each criterion and distinguish missing access from a defect.

## Why Independent Verification Is Required

New architecture, file isolation, review controls and CI affect future distribution.

## What Changed

- Added a standard-library CLI with PowerShell and Bash launchers, project instructions and local Markdown templates.
- Added decision proposals, state handoff, risk classification, Git-pinned task generation, delivery inspection, a word counter and cross-platform tests.

## Acceptance Criteria

- Initialize an empty project twice. Confirm four context files plus AGENTS.md, preserve custom bytes and restore only missing templates.
- Append two sequential proposals and read them back. Preserve owner-confirmed decisions and reject malformed input.
- Transfer committed context between two isolated sessions using separate checkouts. Resume the exact next step without chat history. Record which shells and agents were actually exercised.
- Check REQUIRED, OPTIONAL and NOT NEEDED. Require explicit optional requests. Validate project, origin, branch, full SHA, UTC time, task, reason, changes, criteria, scope, restrictions and evidence fields.
- Reject dirty or detached worktrees, missing origin or context, credential-bearing URLs, traversal, managed links, invalid fields and ambiguous delivery. Confirm no self-approval or automatic feature promotion.
- Run independently without any outside project data. Check repository history, templates, dependencies and workflow permissions for private material, unsafe defaults and licensing issues.

## Verification Scope

- Read the delivery task first. Confirm its parent and sole changed path with both inspect-task scripts. Use a clean checkout of the implementation SHA below the delivery commit for all functional tests.
- Review kit.py, kit.ps1, kit.sh, inspect-task scripts, templates, AGENTS.md, documentation, examples, tests and .github/workflows/ci.yml.
- Run python -m unittest discover -s tests -v and python examples/wordcount/test_count.py. Exercise the README in disposable projects on Linux and Windows where available. Identify skips or unavailable environments.
- Add independent negative probes and a new example input. Inspect CI results separately. Report exact commands, exit codes, environment and observed evidence. Use BLOCKED for unavailable required evidence. Do not publish or submit applications.

## Safety / Restrictions

- Use a fresh context and an isolated checkout of the implementation commit.
- Inspect commands before running them. Do not trust the author's reported results.
- Run checks independently. Do not deploy, publish, change permissions or use production data.
- Do not promote feature status or issue owner approval.

## Expected Result

VERIFICATION RESULT: PASS / FAIL / BLOCKED

Evidence: Include the inspected SHA, environment, commands and observed results.
Issues Found: Include reproduction steps, omissions and risks.
Recommended Next Action: Give one concrete next step.

Independent verification pending.
