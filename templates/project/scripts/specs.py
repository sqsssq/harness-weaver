"""Preview requirement changes, validate task coverage and archive approved deltas."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
import tasks

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "docs/prd/changes.json"


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key " + key)
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def apply_delta(spec, change, revision):
    if not isinstance(change, dict) or set(change) != {"id", "base", "reason", "add", "modify", "remove"}:
        raise ValueError("Expected id, base, reason, add, modify and remove")
    if (not tasks.ids([change["id"]]) or type(change["base"]) is not int
            or change["base"] != revision or not isinstance(change["reason"], str)
            or not change["reason"].strip()):
        raise ValueError("Invalid change ID, reason or stale base revision")
    add, modify, remove = change["add"], change["modify"], change["remove"]
    if not isinstance(add, dict) or not isinstance(modify, dict) or not isinstance(remove, list):
        raise ValueError("Expected add/modify objects and remove array")
    keys = [*add, *modify, *remove]
    if not keys or not tasks.ids(keys):
        raise ValueError("Empty, invalid or overlapping change")
    if set(add) & spec.keys() or (set(modify) | set(remove)) - spec.keys():
        raise ValueError("Change conflicts with current requirement IDs")
    for key, value in {**add, **modify}.items():
        if (not isinstance(value, dict) or set(value) != {"text", "checks"}
                or not isinstance(value["text"], str) or not value["text"].strip()
                or not tasks.ids(value["checks"]) or not value["checks"]):
            raise ValueError("Invalid requirement " + key)
        if spec.get(key) == value:
            raise ValueError("Unchanged requirement " + key)
    return {**{k: v for k, v in spec.items() if k not in remove}, **add, **modify}


def current(extra=None):
    if LEDGER.resolve() != LEDGER:
        raise ValueError("Linked specification path")
    history = read(LEDGER) if LEDGER.exists() else []
    if not isinstance(history, list):
        raise ValueError("Expected change history array")
    if extra is not None:
        history.append(extra)
    spec, seen = {}, set()
    for revision, change in enumerate(history):
        spec = apply_delta(spec, change, revision)
        if change["id"] in seen:
            raise ValueError("Duplicate change ID")
        seen.add(change["id"])
    return history, spec


def analyze(spec, items):
    config = read(ROOT / "config/harness.json")
    configured = {check["name"] for check in config["checks"]}
    errors = []
    coverage = {key: [] for key in spec}
    for task in items.values():
        if task["status"] == "Cancelled":
            continue
        key = task["id"]
        if not task["requirements"]:
            errors.append(key + " has no requirement")
        required = set(task.get("verification", {}).get("required", []))
        for name in sorted(required - configured):
            errors.append(key + " unconfigured check " + name)
        for req in task["requirements"]:
            if req not in spec:
                if task["status"] != "Done":
                    errors.append(key + " unknown requirement " + req)
                continue
            missing = set(spec[req]["checks"]) - required
            if missing:
                errors.append(key + " missing required checks for " + req + " " + ", ".join(sorted(missing)))
            else:
                coverage[req].append(key)
    for req, owners in coverage.items():
        if not owners:
            errors.append("Uncovered requirement " + req)
    return dict(coverage=coverage, errors=errors)


def archive(history):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=LEDGER.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write((json.dumps(history, ensure_ascii=False, indent=2) + "\n").encode())
            out.flush()
            os.fsync(out.fileno())
            if current()[0] != history[:-1]:
                raise ValueError("History changed during review")
            os.replace(tmp, LEDGER)
        finally:
            tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["show", "history", "analyze", "preview", "archive"])
    parser.add_argument("change", nargs="?", type=Path)
    args = parser.parse_args()
    if (args.action in ("preview", "archive")) != bool(args.change):
        parser.error("Only preview and archive require a change JSON file")
    fd = os.open(ROOT, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX if args.action == "archive" else fcntl.LOCK_SH)
        delta = read(args.change) if args.change else None
        if args.change and not isinstance(delta, dict):
            raise ValueError("Expected a change object")
        history, spec = current(delta)
        result = dict(revision=len(history), requirements=spec)
        if args.action == "history":
            result = history
        elif args.action != "show":
            result.update(analyze(spec, tasks.load()))
            if args.action == "archive" and not result["errors"]:
                archive(history)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return int(isinstance(result, dict) and bool(result.get("errors")))
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, KeyError) as error:
        sys.exit(f"BLOCKED {error}")
