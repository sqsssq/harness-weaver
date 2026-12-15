"""Upgrade a generated project using trusted scaffold history. Default to preview."""
import argparse
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "templates/project"
VERSION = ".harnessweaver-version"
HISTORY = dict(zip(
    "0.2.0 0.3.0 0.3.1 0.4.0 0.5.0 0.6.0 0.7.0 0.8.0 0.9.0 1.0.0 1.0.0-rc.1".split(),
    "35b3273 1881ea8 fc8810c 42e2fdf e3f55e9 00afd81 e6ac600 f5a1987 7d4041a 006efb4 1a57ac1".split()))
FILES = [
    "AGENTS.md", ".gitignore", "config/harness.json", "scripts/agent-loop.py",
    "scripts/verify.sh", "docs/meta/CONTEXT_GUIDE.md", "docs/meta/ITERATION_LOOP_GUIDE.md",
    "docs/meta/VERIFICATION_GUIDE.md", "docs/meta/TASK_EXECUTION_GUIDE.md",
    "docs/meta/COMMIT_GUIDE.md", "docs/harness/02-agent-failure-patterns.md",
    "docs/tasks/TASK_TEMPLATE.md", VERSION,
]
HISTORY["1.0.0-rc.2"] = "33923f4"
HISTORY["1.0.0-rc.3"] = "6f0c869"


def snapshot(path):
    if path.resolve() != path or path.is_symlink():
        raise ValueError(f"Unsafe link at {path}")
    if not path.exists():
        return None
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_mode & 0o7000:
        raise ValueError(f"Unsafe file at {path}")
    return [base64.b64encode(path.read_bytes()).decode(), stat.S_IMODE(info.st_mode)]


def content(item):
    return base64.b64decode(item[0], validate=True)


def write(path, item):
    if item is None:
        path.unlink()
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(content(item))
            stream.flush()
            os.fchmod(stream.fileno(), item[1])
            os.fsync(stream.fileno())
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def historical(version):
    if version not in HISTORY:
        raise ValueError("Unsupported scaffold version " + version)
    ref = HISTORY[version]
    def git(*args):
        return subprocess.check_output(["git", "-C", ROOT, *args])
    if git("show", ref + ":VERSION").decode().strip() != version:
        raise ValueError("Unsupported scaffold version " + version)
    names = set(git("ls-tree", "-r", "--name-only", ref).decode().splitlines())
    for name in FILES:
        src = name if name == "scripts/verify.sh" else "templates/project/" + name
        yield name, git("show", ref + ":" + src) if src in names else None


def merge(local, base, incoming):
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for name, data in zip(("local", "old", "new"), (local, base, incoming)):
            path = Path(tmp) / name
            path.write_bytes(data)
            paths.append(path)
        result = subprocess.run(["git", "merge-file", "-p", *paths], stdout=subprocess.PIPE)
        return result.stdout if result.returncode == 0 else None


def plan(target):
    version = content(snapshot(target / VERSION)).decode().strip()
    print("Source", version, "Destination", (ROOT / "VERSION").read_text().strip())
    if (version == (ROOT / "VERSION").read_text().strip()
            and snapshot(target / "scripts/verify.sh") == snapshot(ROOT / "scripts/verify.sh")
            and snapshot(target / "scripts/agent-loop.py") == snapshot(BASE / "scripts/agent-loop.py")):
        return {}
    changes = {}
    conflicts = []
    for name, old in historical(version):
        path = target / name
        before = snapshot(path)
        source = (ROOT if name == "scripts/verify.sh" else BASE) / name
        incoming = source.read_bytes()
        local = content(before) if before else None
        if local == incoming:
            continue
        if name == "config/harness.json" and before:
            print("PRESERVE", name)
            continue
        if name == "scripts/verify.sh" and (local != old or not before or before[1] != 0o755):
            conflicts.append(name)
            continue
        if old == incoming:
            continue
        if not path.parent.is_dir() or (before is None and old is not None):
            conflicts.append(name)
            continue
        data = incoming
        if local != old:
            data = merge(local, old, incoming) if old is not None else None
            if data is None:
                conflicts.append(name)
                continue
        if data != local:
            print("MERGE" if local != old else "UPDATE", name)
            changes[name] = [before, [base64.b64encode(data).decode(), before[1] if before else 0o644]]
    if conflicts:
        raise ValueError("Conflicts: " + ", ".join(conflicts))
    return changes


def backup(target, changes):
    folder = Path(tempfile.mkdtemp(prefix=".hw-backup-", dir=target.parent))
    data = json.dumps({"target": str(target), "changes": changes}).encode()
    path = folder / (hashlib.sha256(data).hexdigest() + ".json")
    write(path, [base64.b64encode(data).decode(), 0o600])
    print("BACKUP", path, flush=True)
    return path


def restore(target, path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != path.stem:
        raise ValueError("Backup checksum mismatch")
    record = json.loads(raw)
    if record["target"] != str(target):
        raise ValueError("Backup belongs to another target")
    pending = []
    for name, (before, after) in record["changes"].items():
        if name not in FILES:
            raise ValueError("Unexpected backup path")
        current = snapshot(target / name)
        if current == before:
            continue
        if current != after:
            raise ValueError(f"Rollback conflict: {name}. Preserve later edits before recovery.")
        pending.append((target / name, before, after))
    for file, before, after in pending:
        if snapshot(file) != after:
            raise ValueError(f"Concurrent edit: {file}")
        write(file, before)
    print("RESTORED", len(pending))


def migrate(target, changes):
    path = backup(target, changes)
    try:
        for name, (before, after) in changes.items():
            if snapshot(target / name) != before:
                raise ValueError(f"Concurrent edit: {name}")
            write(target / name, after)
        verifier = target / "scripts/verify.sh"
        if snapshot(verifier) != snapshot(ROOT / "scripts/verify.sh"):
            raise ValueError("Unexpected verifier content or permissions")
        subprocess.run(["bash", verifier, "--strict-instance"], cwd=target, check=True)
        for name, (_, after) in changes.items():
            if snapshot(target / name) != after:
                raise ValueError(f"File changed during verification: {name}")
    except BaseException:
        restore(target, path)
        raise
    print("MIGRATED", target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--rollback", type=Path, metavar="BACKUP")
    args = parser.parse_args()
    target = args.target.resolve(strict=True)
    if target == ROOT or ROOT in target.parents or not target.is_dir():
        raise ValueError("Choose an external generated project")
    fd = os.open(target, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.rollback:
            restore(target, args.rollback)
            return
        if snapshot(target / VERSION) is None:
            raise ValueError("No scaffold version. Use compare-project.py for manual adoption.")
        changes = plan(target)
        if changes and args.apply:
            migrate(target, changes)
        else:
            print("PREVIEW" if changes else "NO CHANGES")
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        sys.exit(f"BLOCKED {exc}")
