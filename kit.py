"""Portable, file-backed project handoffs. Only the builder side of the gate."""
import argparse
import datetime as dt
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import unicodedata

TEMPLATES = Path(__file__).resolve().parent / "templates"
CONTEXT = ("CONTEXT.md", "DECISIONS.md", "CURRENT_STATE.md", "NEXT.md")
LEVELS = {"change": "REQUIRED", "editorial": "OPTIONAL", "discussion": "NOT NEEDED"}
PENDING = "Independent verification pending."


def field(value):
    if not value.strip() or len(value) > 2048 or any(
        unicodedata.category(c).startswith("C") or c in "\u2028\u2029" for c in value
    ):
        raise ValueError("expected one nonempty line of up to 2048 printable characters")
    return value.strip()


def validate(path, directory=False):
    """Reject existing links, Windows junctions and special files before use."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
        raise ValueError(f"link or reparse point refused: {path.name}")
    if directory:
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError("expected a project directory")
    elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError(f"expected an unlinked regular file: {path.name}")


def project(raw):
    path = Path(field(raw))
    if ".." in path.parts or (os.name == "nt" and (
        raw.startswith(("\\\\", "//")) or ":" in raw[len(path.drive):]
        or (path.drive and not path.is_absolute())
    )):
        raise ValueError("use a local path without parent traversal")
    path = path.absolute()
    if path.parent == path or any(
        x.rstrip(" .").casefold() == ".git" for x in path.parts
    ):
        raise ValueError("select an existing project directory outside Git metadata")
    for parent in (*reversed(path.parents), path):
        validate(parent, directory=True)
    if not path.is_dir():
        raise ValueError("project directory does not exist")
    return path


def template(name):
    return (TEMPLATES / name).read_text(encoding="utf-8")


def replace(path, text):
    validate(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(text.encode("utf-8"))
        except BaseException:
            stream.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def git(root, *args, check_ignore=False):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    result = subprocess.run(
        ["git", "-C", str(root), *args], env=env, capture_output=True, timeout=30
    )
    if check_ignore and result.returncode == 1:
        return ""
    if result.returncode:
        raise ValueError(f"git {args[0]} failed; check repository, branch and origin")
    return result.stdout.decode("utf-8").rstrip("\r\n")


def identity(root):
    if git(root, "rev-parse", "--show-prefix"):
        raise ValueError("select the Git worktree root")
    branch = field(git(root, "symbolic-ref", "--short", "HEAD"))
    return branch, git(root, "rev-parse", "--verify", "HEAD^{commit}")


def gate(root, ai, args):
    level = LEVELS[args.kind]
    print("CHECK:", level)
    print("Reason:", args.reason)
    if level == "NOT NEEDED" or (level == "OPTIONAL" and not args.request):
        print("No task generated. Existing reviews are unchanged.")
        return
    if not all((args.task, args.changed, args.accept, args.scope)):
        raise ValueError("provide --task, --changed, --accept and --scope")
    branch, commit = identity(root)
    if git(root, "status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("commit or set aside all work before generating a task")
    repo = git(root, "remote", "get-url", "origin")
    origin = re.fullmatch(
        r"(?:https://[\w.-]+/|git@[\w.-]+:)([\w.-]+(?:/[\w.-]+)+)", repo, re.ASCII
    )
    if not origin or any(part in (".", "..") for part in origin[1].split("/")):
        raise ValueError("use a credential-free HTTPS or git@host:group/project origin")
    directory = ai / "handoff"
    validate(directory, directory=True)
    target = directory / "VERIFY_TASK.md"
    validate(target)
    if target.exists() and not args.replace_task:
        raise ValueError("review the previous task first, then use --replace-task")
    if git(root, "check-ignore", "--", ".ai/handoff/VERIFY_TASK.md", check_ignore=True):
        raise ValueError("task is ignored by Git")
    for name in CONTEXT:
        git(root, "cat-file", "-e", "HEAD:.ai/" + name)

    def bullets(items):
        return "\n".join("- " + item for item in items)

    text = template(target.name).format(
        project=field(root.name), repo=repo, branch=branch, commit=commit, level=level,
        time=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        task=args.task, reason=args.reason, changes=bullets(args.changed),
        criteria=bullets(args.accept), scope=bullets(args.scope)
    )
    if level == "OPTIONAL":
        text = text.replace("## Why Independent Verification Is Required",
                            "## Why Independent Verification Was Requested", 1)
    directory.mkdir(exist_ok=True)
    replace(target, text)
    print(".ai/handoff/VERIFY_TASK.md targets", commit)
    print(PENDING)


def run(args):
    root = project(args.project)
    ai = root / ".ai"
    validate(ai, directory=True)
    paths = [ai / name for name in CONTEXT]
    for path in paths:
        validate(path)
    date = dt.date.today().isoformat()
    if args.command == "init":
        entry = root / "AGENTS.md"
        validate(entry)
        ai.mkdir(exist_ok=True)
        for path in [*paths, entry]:
            if path.exists():
                print("Kept", path.name)
                continue
            content = template(path.name).replace("{date}", date)
            with path.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(content)
            print("Created", path.name)
        return
    if any(not path.is_file() for path in paths):
        raise ValueError("missing context; run init and review the restored templates")
    _, decisions, state, next_step = paths
    if args.command == "read":
        for path in paths:
            print(f"--- .ai/{path.name} ---")
            print(path.read_text(encoding="utf-8-sig"))
    elif args.command == "decide":
        old = decisions.read_text(encoding="utf-8-sig")
        numbers = [int(n) for n in re.findall(r"^## D-(\d+)\b", old, re.M)]
        if numbers != list(range(1, len(numbers) + 1)):
            raise ValueError("repair decision numbering before appending")
        key = f"D-{len(numbers) + 1:03d}"
        replace(decisions, old.rstrip() + f"\n\n## {key} — {args.title}\nDate: {date}\n"
                f"Status: PROPOSED\nDecision: {args.decision}\nReason: {args.reason}\n"
                f"Impact: {args.impact}\nSource: {args.source}\n")
        print(key, "PROPOSED")
    elif args.command == "handoff":
        branch, commit = identity(root)
        previous = state.read_text(encoding="utf-8-sig")
        replace(state, f"# Current state\n\nCompleted: {args.done}\n"
                f"Verified (author only): {args.evidence}\nEnvironment: {args.environment}\n"
                f"Branch / deployment: {branch} / {args.deployment}\nBase commit: {commit}\n"
                f"Blockers: {args.blockers}\nLast updated: {date}\n\n{PENDING}\n")
        try:
            replace(next_step, f"# Next\n\n{args.next}\n")
        except OSError:
            replace(state, previous)
            raise
        print("Review and commit CURRENT_STATE.md and NEXT.md together.")
        print(PENDING)
    else:
        gate(root, ai, args)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name, help_text, required=()):
        sub = commands.add_parser(name, help=help_text, allow_abbrev=False)
        sub.add_argument("project", help="existing project directory")
        for option in required:
            sub.add_argument("--" + option, type=field, required=True)
        return sub

    command("init", "create missing files, keep all existing files")
    command("read", "print the four context files in order")
    command("decide", "append a proposal", ("title", "decision", "reason", "impact", "source"))
    handoff = command("handoff", "replace state and next step in a Git project",
                      ("done", "evidence", "environment", "blockers", "next"))
    handoff.add_argument("--deployment", type=field, default="unrecorded")
    check = command("gate", "classify work and prepare a review", ("reason",))
    check.add_argument("--kind", choices=LEVELS, required=True)
    check.add_argument("--request", action="store_true", help="request optional review")
    check.add_argument("--replace-task", action="store_true", help="replace committed task")
    check.add_argument("--task", type=field)
    for item in ("changed", "accept", "scope"):
        check.add_argument("--" + item, type=field, action="append", help="repeat for each item")
    run(parser.parse_args())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print("kit:", exc, file=sys.stderr)
        sys.exit(2)
