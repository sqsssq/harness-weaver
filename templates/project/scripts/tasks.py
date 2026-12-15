"""Query and update opted-in Markdown tasks without dispatching work."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile

TASKS = Path(__file__).resolve().parents[1] / "docs/tasks"
STATES = ["Draft", "Ready", "In Progress", "Review Ready", "Approved", "Committed", "Done"]
NEXT = dict(zip(STATES, STATES[1:]))
META = re.compile(r"^~~~harness-task[ \t]*\n(.*?)^~~~[ \t]*$", re.M | re.S)
STATUS = re.compile(r"^## Status\n(?:\n)*([^\n]+)", re.M)
IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}")


def ids(values):
    return (isinstance(values, list) and all(isinstance(x, str) and IDENT.fullmatch(x) for x in values)
            and len(values) == len(set(values)))


def load():
    tasks = {}
    for path in sorted(TASKS.glob("*.md")):
        if path.name in ("README.md", "TASK_TEMPLATE.md", "ENGINE.md"):
            continue
        if path.is_symlink():
            raise ValueError(f"Refusing linked task {path.name}")
        text = path.read_text(encoding="utf-8")
        if "~~~harness-task" not in text:
            print("Unmanaged", path.name, file=sys.stderr)
            continue
        blocks = META.findall(text)
        statuses = STATUS.findall(text)
        if len(blocks) != 1 or len(statuses) != 1 or statuses[0] not in STATES + ["Blocked", "Cancelled"]:
            raise ValueError(f"Invalid task block or status in {path.name}")
        meta = json.loads(blocks[0])
        if not isinstance(meta, dict) or set(meta) - {"id", "priority", "depends_on", "requirements", "verification", "risk"}:
            raise ValueError(f"Invalid metadata in {path.name}")
        key = meta.get("id")
        if not isinstance(key, str) or not IDENT.fullmatch(key) or key in tasks:
            raise ValueError(f"Invalid or duplicate ID in {path.name}")
        meta.setdefault("priority", "medium")
        meta.setdefault("depends_on", [])
        meta.setdefault("requirements", [])
        if (meta["priority"] not in ("high", "medium", "low") or not ids(meta["depends_on"])
                or not ids(meta["requirements"]) or meta.get("risk", "low") not in ("low", "medium", "high")):
            raise ValueError(f"Invalid priority, risk or dependencies in {key}")
        if "verification" in meta:
            contract = meta["verification"]
            if (not isinstance(contract, dict) or set(contract) - {"required", "optional"}
                    or not contract.get("required") or not ids(contract["required"])
                    or not ids(contract.get("optional", []))
                    or set(contract["required"]).intersection(contract.get("optional", []))):
                raise ValueError(f"Invalid verification in {key}")
        tasks[key] = dict(meta, status=statuses[0], file=path.name)
    visited = set()

    def visit(key, stack):
        if key not in tasks:
            raise ValueError("Unknown dependency " + key)
        if key in stack:
            raise ValueError("Dependency cycle " + " -> ".join(stack + [key]))
        if key not in visited:
            for dep in tasks[key]["depends_on"]:
                visit(dep, stack + [key])
            visited.add(key)

    for key in tasks:
        visit(key, [])
    for task in tasks.values():
        task["waiting_for"] = [dep for dep in task["depends_on"] if tasks[dep]["status"] != "Done"]
    return tasks


def eligible(task):
    return task["status"] in ("Ready", "In Progress") and not task["waiting_for"]


def update(task, state):
    old = task["status"]
    allowed = {NEXT.get(old)}
    if old in ("Draft", "Ready", "In Progress", "Review Ready", "Blocked"):
        allowed.update(("Blocked", "Cancelled"))
    if old == "Blocked":
        allowed.add("Ready")
    if old == "Review Ready":
        allowed.add("In Progress")
    if state not in allowed or state == old or (task["waiting_for"] and state not in ("Ready", "Blocked", "Cancelled")):
        raise ValueError(f"Transition blocked: {old} -> {state}")
    path = TASKS / task["file"]
    raw = path.read_bytes()
    text = raw.decode()
    newline = "\r\n" if b"\r\n" in raw else "\n"
    text = text.replace("\r\n", "\n")
    match = STATUS.search(text)
    if not match or match[1] != old:
        raise ValueError("Task changed, reload")
    changed = text[:match.start(1)] + state + text[match.end(1):]
    with tempfile.NamedTemporaryFile(dir=TASKS, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(changed.replace("\n", newline).encode())
            stream.flush()
            os.fchmod(stream.fileno(), path.stat().st_mode & 0o777)
            if path.is_symlink() or path.read_bytes() != raw:
                raise ValueError("Concurrent task edit")
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["status", "ready", "next", "blocked", "set"])
    parser.add_argument("args", nargs="*")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--review", help="verified run ID for approval")
    args = parser.parse_args()
    tasks = load()
    if args.command == "set":
        if len(args.args) != 2 or args.args[0] not in tasks:
            parser.error("set ID 'Status'")
        selected = tasks[args.args[0]]
        if args.args[1] == "Approved" and (selected.get("risk") in ("medium", "high") or args.review):
            if not args.review:
                raise ValueError("Approval requires --review RUN")
            sys.dont_write_bytecode = True
            import review
            review.validate(selected, args.review)
        update(selected, args.args[1])
        tasks = load()
    elif args.args:
        parser.error("Unexpected arguments")
    rows = sorted(tasks.values(), key=lambda t: (t["status"] != "In Progress",
                  ["high", "medium", "low"].index(t["priority"]), t["id"]))
    if args.command == "ready":
        rows = [t for t in rows if eligible(t) and t["status"] == "Ready"]
    elif args.command == "next":
        rows = [t for t in rows if eligible(t)][:1]
    elif args.command == "blocked":
        rows = [t for t in rows if t["status"] == "Blocked" or
                (t["waiting_for"] and t["status"] in ("Ready", "In Progress"))]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False))
    elif not rows:
        print("No matching tasks")
    else:
        for t in rows:
            print(t["id"], t["status"], t["priority"], t["file"],
                  "waiting for " + ", ".join(t["waiting_for"]) if t["waiting_for"] else "")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        sys.exit(f"BLOCKED {error}")
