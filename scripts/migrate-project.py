"""Upgrade a generated project using trusted scaffold history. Default to preview."""
import argparse
import base64
import difflib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "templates/project"
VERSION = ".harnessweaver-version"
MANIFEST = ".harnessweaver-manifest.json"
HISTORY = dict(zip(
    "0.2.0 0.3.0 0.3.1 0.4.0 0.5.0 0.6.0 0.7.0 0.8.0 0.9.0 1.0.0 1.0.0-rc.1".split(),
    "35b3273 1881ea8 fc8810c 42e2fdf e3f55e9 00afd81 e6ac600 f5a1987 7d4041a 006efb4 1a57ac1".split()))
FILES = [
    "scripts/review.py",
    "scripts/specs.py",
    "scripts/tasks.py", "docs/tasks/ENGINE.md",
    "AGENTS.md", ".gitignore", "config/harness.json", "scripts/agent-loop.py",
    "scripts/verify.sh", "docs/meta/CONTEXT_GUIDE.md", "docs/meta/ITERATION_LOOP_GUIDE.md",
    "docs/meta/VERIFICATION_GUIDE.md", "docs/meta/TASK_EXECUTION_GUIDE.md",
    "docs/meta/COMMIT_GUIDE.md", "docs/harness/02-agent-failure-patterns.md",
    "docs/tasks/TASK_TEMPLATE.md", VERSION,
]
HISTORY["1.0.0-rc.2"] = "33923f4"
HISTORY["1.0.0-rc.3"] = "6f0c869"
HISTORY["1.0.0-stable"] = "01b7202"
HISTORY["1.1.0"] = "2ccb8ec"
MODULES = {
    "tasks": ["scripts/tasks.py", "scripts/specs.py", "scripts/review.py", "docs/tasks/ENGINE.md"],
    "loop": [".gitignore", "config/harness.json", "scripts/agent-loop.py"],
    "guides": ["docs/meta/CONTEXT_GUIDE.md", "docs/meta/ITERATION_LOOP_GUIDE.md"],
}
POLICY = {"AGENTS.md", "docs/meta/COMMIT_GUIDE.md"}
BUNDLE = ROOT / "migration" / "baselines.zip"
HISTORY["1.5.0"] = "11e820c"
HISTORY["1.4.0"] = "873fb33"
HISTORY["1.3.0"] = "7ba81d2"
HISTORY["1.2.1"] = "a6b40b4"
HISTORY["1.2.0"] = "dc5f16d"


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


def historical(version, verifier):
    with zipfile.ZipFile(BUNDLE) as bundle:
        index = json.loads(bundle.read("index.json"))
        if version == "1.0.0" and verifier:
            digest = hashlib.sha256(content(verifier)).hexdigest()
            if digest == index["1.0.0-stable"]["scripts/verify.sh"]:
                version = "1.0.0-stable"
        if version not in index or version not in HISTORY:
            raise ValueError("Unsupported scaffold version " + version)
        for name in FILES:
            digest = index[version][name]
            data = bundle.read(digest) if digest else None
            if data is not None and hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Invalid migration baseline for " + name)
            yield name, data


def from_git(version):
    if version not in HISTORY:
        raise ValueError("Unsupported scaffold version " + version)
    ref = HISTORY[version]
    def git(*args):
        return subprocess.check_output(["git", "-C", ROOT, *args])
    if git("show", ref + ":VERSION").decode().strip() != version.replace("-stable", ""):
        raise ValueError("Unsupported scaffold version " + version)
    names = set(git("ls-tree", "-r", "--name-only", ref).decode().splitlines())
    for name in FILES:
        src = name if name == "scripts/verify.sh" else "templates/project/" + name
        yield name, git("show", ref + ":" + src) if src in names else None


def merge(local, base, incoming, explain=False):
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for name, data in zip(("local", "old", "new"), (local, base, incoming)):
            path = Path(tmp) / name
            path.write_bytes(data)
            paths.append(path)
        result = subprocess.run(["git", "merge-file", "-p", "--diff3",
                                 "-L", "project", "-L", "baseline", "-L", "incoming", *paths],
                                stdout=subprocess.PIPE)
        if explain and result.returncode:
            active = False
            for line in result.stdout.decode(errors="replace").splitlines():
                if line == "<<<<<<< project":
                    active = True
                if active:
                    print(line.encode("unicode_escape").decode())
                if line == ">>>>>>> incoming":
                    active = False
        return result.stdout if result.returncode == 0 else None


def resolve(name, local, base, incoming):
    # Preserve local line endings. Only retry text conflicts for documentation.
    crlf = b"\r\n" in local and b"\n" not in local.replace(b"\r\n", b"")
    if crlf:
        local = local.replace(b"\r\n", b"\n")
    if name == ".gitignore" and incoming == base + b"/.harness/runs/\n":
        if unsafe_negation(local):
            return None
        result = local
        if b"/.harness/runs/" not in local.splitlines():
            result += (b"" if local.endswith(b"\n") else b"\n") + b"/.harness/runs/\n"
        print("RESOLVED", name, "preserved local ignore rules")
    else:
        result = merge(local, base, incoming)
        if result is None and name == "AGENTS.md":
            # Separate an appended project section from a changed final template line.
            tail = base.rstrip().splitlines()[-1]
            if local.count(tail) == 1:
                prefix, _, suffix = local.partition(tail)
                if suffix.startswith(b"\n\n## "):
                    merged = merge(prefix + tail + b"\n", base, incoming)
                    if merged is not None:
                        result = merged.rstrip(b"\n") + suffix
                        print("RESOLVED", name, "preserved appended project section")
        if result is None and name.endswith(".md"):
            result = independent_edits(local, base, incoming)
            if result is not None:
                print("RESOLVED", name, "independent line edits")
    if result is not None and crlf:
        result = result.replace(b"\n", b"\r\n")
    return result


def independent_edits(local, base, incoming):
    lines = base.splitlines(True)
    edits = []
    for text in (local, incoming):
        updated = text.splitlines(True)
        for op, start, end, a, b in difflib.SequenceMatcher(None, lines, updated, autojunk=False).get_opcodes():
            if op == "equal":
                continue
            edit = (start, end, updated[a:b])
            if edit in edits:
                continue
            for i, j, _ in edits:
                if max(i, start) < min(j, end) or (i == j and start <= i <= end) or (start == end and i <= start <= j):
                    return None
            edits.append(edit)
    for start, end, replacement in sorted(edits, reverse=True):
        lines[start:end] = replacement
    return b"".join(lines)


def unsafe_negation(data):
    # Only literal exceptions outside .harness are demonstrably unrelated.
    return any(line.startswith(b"!") and (line[1:].lstrip(b"/").startswith(b".harness")
               or any(c in line for c in (b"*", b"?", b"[", b"\\")))
               for line in data.splitlines())


def identify(target):
    marker = snapshot(target / VERSION)
    if marker:
        return content(marker).decode().strip()
    with zipfile.ZipFile(BUNDLE) as bundle:
        fingerprints = json.loads(bundle.read("legacy.json"))
    if fingerprints and all((entry := snapshot(target / name)) and
                            hashlib.sha256(content(entry)).hexdigest() == digest
                            for name, digest in fingerprints.items()):
        return "0.1.0"
    return None


def migration_state(target, version):
    entry = snapshot(target / MANIFEST)
    data = json.loads(content(entry)) if entry else dict(schema=1, scaffold_version=version, modules={})
    if (not isinstance(data, dict) or data.get("schema") != 1
            or data.get("scaffold_version") != version or not isinstance(data.get("modules"), dict)
            or set(data["modules"]) - MODULES.keys()):
        raise ValueError("Inconsistent module manifest")
    verifier = snapshot(target / "scripts/verify.sh")
    old = dict(historical(version, verifier)) if version in HISTORY else {}
    for module, release in data["modules"].items():
        if release == version:
            continue
        if release == (ROOT / "VERSION").read_text().strip():
            baseline = {name: (BASE / name).read_bytes() for name in MODULES[module]}
        else:
            baseline = dict(historical(release, verifier))
        for name in MODULES[module]:
            if name not in (".gitignore", "config/harness.json"):
                old[name] = baseline[name]
    return data, old


def record(target, data, modules, preserve, changes):
    release = (ROOT / "VERSION").read_text().strip()
    before = snapshot(target / MANIFEST)
    if before and not changes and all(data["modules"].get(m) == release for m in modules or MODULES):
        return
    data["modules"].update(dict.fromkeys(modules or MODULES, release))
    if not modules:
        data["scaffold_version"] = release
    data.update(last_operation="selective" if modules else "upgrade",
                policy="preserved" if preserve or modules else "merged",
                verification="project" if modules else "template")
    encoded = (json.dumps(data, indent=2) + "\n").encode()
    print("TRACK", MANIFEST, data["modules"])
    changes[MANIFEST] = [before, [base64.b64encode(encoded).decode(), before[1] if before else 0o644]]


def module_plan(target, version, selected, command, old):
    print("Detected", version or "unversioned", "Modules", *selected, "Version marker unchanged")
    verifier = snapshot(target / "scripts/verify.sh")
    if verifier:
        print("PRESERVE scripts/verify.sh (not executed)")
    if command is not None and not verifier:
        raise ValueError("No existing scripts/verify.sh")
    changes = {}
    for name in dict.fromkeys(f for module in selected for f in MODULES[module]):
        path = target / name
        before = snapshot(path)
        local = content(before) if before else None
        if name == ".gitignore":
            data = local or b""
            if unsafe_negation(data):
                raise ValueError("Review .gitignore negations affecting run logs")
            if b"/.harness/runs/" in data.splitlines():
                continue
            newline = b"\r\n" if b"\r\n" in data else b"\n"
            incoming = data + (newline if data and not data.endswith(b"\n") else b"") + b"/.harness/runs/" + newline
        else:
            incoming = (BASE / name).read_bytes()
        if name == "config/harness.json":
            if before:
                print("PRESERVE", name, "review existing checks and structure_argv")
                continue
            config = json.loads(incoming)
            config["structure_argv"] = None
            if command is not None:
                config["checks"] = [dict(level="L3", name="existing", argv=["bash", "scripts/verify.sh", *command])]
                print("CONNECT scripts/verify.sh", *command, "on future loop runs only")
            else:
                print("SETUP required: configure trusted checks before running the loop")
            incoming = (json.dumps(config, indent=2) + "\n").encode()
        if local == incoming:
            continue
        if before and name != ".gitignore" and local != old.get(name):
            raise ValueError("Module collision: " + name)
        print("UPDATE" if before else "ADD", name)
        changes[name] = [before, [base64.b64encode(incoming).decode(), before[1] if before else 0o644]]
    return changes


def plan(target, version, baseline, explain=False, preserve_policy=False):
    print("Source", version, "Destination", (ROOT / "VERSION").read_text().strip())
    if version == (ROOT / "VERSION").read_text().strip():
        if (content(snapshot(target / "scripts/verify.sh")) == (ROOT / "scripts/verify.sh").read_bytes()
                and snapshot(target / "scripts/agent-loop.py")):
            return {}
        raise ValueError("Current version with missing runner or customized verifier. Review manually.")
    changes = {}
    conflicts = []
    for name, old in baseline.items():
        path = target / name
        before = snapshot(path)
        source = (ROOT if name == "scripts/verify.sh" else BASE) / name
        incoming = source.read_bytes()
        local = content(before) if before else None
        if local == incoming:
            continue
        if preserve_policy and name in POLICY and before:
            print("PRESERVE", name, "existing approval and commit policy")
            continue
        if name == "config/harness.json" and before:
            print("PRESERVE", name)
            continue
        if name == "scripts/verify.sh" and (local != old or not before or before[1] != 0o755):
            print("CUSTOM verifier: use --modules loop guides to keep the existing entry point")
            conflicts.append(name)
            continue
        if old == incoming:
            continue
        if not path.parent.is_dir() or (before is None and old is not None):
            conflicts.append(name)
            continue
        data = incoming
        if local != old:
            data = resolve(name, local, old, incoming) if old is not None else None
            if data is None:
                print("CONFLICT", name, "overlapping edits or independently created file")
                if explain and old is not None and name.endswith(".md"):
                    merge(local.replace(b"\r\n", b"\n"), old, incoming, explain=True)
                conflicts.append(name)
                continue
        if data != local:
            print("MERGE" if local != old else "UPDATE", name)
            changes[name] = [before, [base64.b64encode(data).decode(), before[1] if before else 0o644]]
    if conflicts:
        raise ValueError("Conflicts: " + ", ".join(conflicts))
    if "config/harness.json" in changes:
        print("SETUP required: configure trusted checks before running the loop")
    return changes


def backup(target, changes):
    folder = Path(tempfile.mkdtemp(prefix=".hw-backup-", dir=target.parent))
    created = {str(p.relative_to(target)) for name in changes for p in (target / name).parents
               if target in p.parents and not p.exists()}
    data = json.dumps({"target": str(target), "changes": changes, "directories": sorted(created)}).encode()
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
        if name not in FILES and name != MANIFEST:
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
    for directory in reversed(record.get("directories", [])):
        if directory not in ("docs", "docs/meta", "docs/tasks", "scripts", "config"):
            raise ValueError("Unexpected directory in backup")
        folder = target / directory
        if folder.resolve() == folder and folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    print("RESTORED", len(pending))


def migrate(target, changes, partial):
    path = backup(target, changes)
    try:
        for name, (before, after) in changes.items():
            if snapshot(target / name) != before:
                raise ValueError(f"Concurrent edit: {name}")
            (target / name).parent.mkdir(parents=True, exist_ok=True)
            write(target / name, after)
        if partial:
            if "tasks" in partial:
                compile((target / "scripts/review.py").read_bytes(), "review.py", "exec")
                compile((target / "scripts/specs.py").read_bytes(), "specs.py", "exec")
                compile((target / "scripts/tasks.py").read_bytes(), "tasks.py", "exec")
            if "loop" in partial:
                compile((target / "scripts/agent-loop.py").read_bytes(), "agent-loop.py", "exec")
                json.loads((target / "config/harness.json").read_bytes())
            print("Module files only. Project checks not run.")
        else:
            verifier = target / "scripts/verify.sh"
            if verifier.read_bytes() != (ROOT / "scripts/verify.sh").read_bytes() or not os.access(verifier, os.X_OK):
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
    parser.add_argument("--modules", nargs="+", choices=MODULES)
    parser.add_argument("--adopt", action="store_true", help="add modules to an unversioned project")
    parser.add_argument("--preserve-policy", action="store_true", help="keep local agent and commit rules intact")
    parser.add_argument("--connect-verifier", choices=("default", "all", "strict"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--explain", action="store_true", help="preview with private Markdown conflict excerpts")
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--rollback", type=Path, metavar="BACKUP")
    args = parser.parse_args()
    target = args.target.resolve(strict=True)
    if target == ROOT or ROOT in target.parents or not target.is_dir():
        raise ValueError("Choose an external generated project")
    fd = os.open(target, os.O_RDONLY)
    try:
        lock = fcntl.LOCK_EX if args.apply or args.rollback else fcntl.LOCK_SH
        fcntl.flock(fd, lock | fcntl.LOCK_NB)
        if args.rollback:
            restore(target, args.rollback)
            return
        version = identify(target)
        modules = args.modules
        if args.adopt:
            if version is not None:
                raise ValueError("Recognized project. Use --modules instead of --adopt.")
            modules = modules or list(MODULES)
        elif version is None:
            raise ValueError("Unrecognized project. Preview --adopt first.")
        elif version == "0.1.0":
            modules = modules or list(MODULES)
        if modules and version and version not in HISTORY and version not in ("0.1.0", (ROOT / "VERSION").read_text().strip()):
            raise ValueError("Unsupported scaffold version " + version)
        if args.connect_verifier and "loop" not in (modules or []):
            raise ValueError("Verifier connection requires the loop module")
        command = {"default": [], "all": ["--all"], "strict": ["--strict-instance"]}.get(args.connect_verifier)
        data, baseline = migration_state(target, version)
        changes = (module_plan(target, version, modules, command, baseline) if modules else
                   plan(target, version, baseline, args.explain, args.preserve_policy))
        record(target, data, modules, args.preserve_policy, changes)
        if changes and args.apply:
            migrate(target, changes, modules)
        else:
            print("PREVIEW" if changes else "NO CHANGES")
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        sys.exit(f"BLOCKED {exc}")
