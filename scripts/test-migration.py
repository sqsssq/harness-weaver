"""Exercise historical projects, including a SQLite application, outside the checkout."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def execute(*args, ok=True, cwd=ROOT):
    result = subprocess.run(args, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if (result.returncode == 0) != ok:
        raise AssertionError(result.stdout)
    return result.stdout


def tree(folder):
    return {p.relative_to(folder): (p.read_bytes(), p.stat().st_mode)
            for p in folder.rglob("*") if p.is_file()}


def exercise(tmp, ref):
    original = tmp / "source"
    original.mkdir()
    archive = tmp / "base.tar"
    execute("git", "archive", "-o", archive, ref)
    execute("tar", "-xf", archive, "-C", original)
    target = tmp / "old project"
    execute("bash", original / "scripts/init-project.sh", "--target", target,
            "--config", original / "config/init-project.example.env")

    # Extract without Git metadata or the executable bits often lost by ZIP tools.
    source = tmp / "offline source"
    with zipfile.ZipFile(tmp / "source.zip", "w") as bundle:
        for name in ("VERSION", "scripts/migrate-project.py", "scripts/verify.sh", "migration/baselines.zip"):
            bundle.write(ROOT / name, name)
        for path in (ROOT / "templates/project").rglob("*"):
            if path.is_file():
                bundle.write(path, path.relative_to(ROOT))
    with zipfile.ZipFile(tmp / "source.zip") as bundle:
        bundle.extractall(source)
    assert not (source / ".git").exists()

    def migrate(*args, **kwargs):
        return execute(sys.executable, "scripts/migrate-project.py", "--target", target, *args,
                       cwd=source, **kwargs)

    rules = target / "AGENTS.md"
    rules.write_text("# Offline only\n\n" + rules.read_text())
    if ref == "35b3273":
        unchanged = rules.read_text()
        rules.write_text(unchanged.rstrip() + "\n\n## Local policy\nKeep approvals.\n")
        assert "preserved appended project section" in migrate()
        rules.write_text(unchanged.replace("-> Run verification", "-> Require human sign-off before testing"))
        conflict = tree(target)
        assert "CONFLICT AGENTS.md" in migrate("--apply", ok=False)
        detail = migrate("--explain", ok=False)
        assert all(label in detail for label in ("<<<<<<< project", "||||||| baseline", ">>>>>>> incoming", "human sign-off"))
        assert tree(target) == conflict and not list(tmp.glob(".hw-backup-*"))
        protected = migrate("--preserve-policy", "--apply")
        assert rules.read_bytes() == conflict[Path("AGENTS.md")][0]
        migrate("--rollback", protected.split("BACKUP ")[1].splitlines()[0])
        assert tree(target) == conflict
        rules.write_bytes(unchanged.replace("-> Review diff", "-> Review diff with owner").replace("\n", "\r\n").encode())
        ignore = target / ".gitignore"
        ignore.write_text(ignore.read_text() + "!.env.example\nlocal.db\n")
    task = target / "docs/tasks/local.md"
    task.write_text("Do not drop user data.")
    db = target / "expenses.db"
    with sqlite3.connect(db) as connection:
        connection.execute("create table expenses(cents integer)")
        connection.executemany("insert into expenses values (?)", [(10,), (20,), (29,)])
    connection.close()
    app = target / "summary.py"
    app.write_text("import sqlite3\nprint(sqlite3.connect('expenses.db').execute('select sum(cents) from expenses').fetchone()[0])\n")
    config = target / "config/harness.json"
    if config.exists():
        settings = json.loads(config.read_text())
        settings["checks"] = [dict(level="L3", name="ledger", argv=[sys.executable, "summary.py"])]
        config.write_text(json.dumps(settings))
    before = tree(target)
    assert execute(sys.executable, app, cwd=target).strip() == "59"
    if ref == "dc5f16d":
        partial = migrate("--modules", "loop", "--apply")
        state = json.loads((target / ".harnessweaver-manifest.json").read_text())
        assert state["scaffold_version"] == "1.2.0"
        assert state["modules"]["loop"] == (ROOT / "VERSION").read_text().strip()
        intermediate = tree(target)
        full = migrate("--apply")
        assert (target / "scripts/tasks.py").is_file()
        migrate("--rollback", full.split("BACKUP ")[1].splitlines()[0])
        assert tree(target) == intermediate
        migrate("--rollback", partial.split("BACKUP ")[1].splitlines()[0])
        assert tree(target) == before
    assert "PREVIEW" in migrate("--dry-run")
    assert before == tree(target)
    result = migrate("--apply")
    if ref == "35b3273":
        assert "RESOLVED AGENTS.md" in result and "RESOLVED .gitignore" in result
        assert b"Review diff with owner\r\n" in rules.read_bytes()
        assert "repair within the loop limits" in rules.read_text()
        assert "local.db\n/.harness/runs/" in ignore.read_text()
    saved = Path(result.split("BACKUP ")[1].splitlines()[0])
    manifest = json.loads((target / ".harnessweaver-manifest.json").read_text())
    assert manifest["modules"]["loop"] == manifest["scaffold_version"] == (ROOT / "VERSION").read_text().strip()
    assert saved.stat().st_mode & 0o777 == 0o600
    assert "NO CHANGES" in migrate("--apply")
    assert "Offline only" in rules.read_text() and "Verification Integrity" in rules.read_text()
    assert execute(sys.executable, app, cwd=target).strip() == "59"
    assert task.read_text() == "Do not drop user data."
    if Path("config/harness.json") in before:
        assert before[Path("config/harness.json")][0] == config.read_bytes()
        assert "REVIEW_READY" in execute("bash", "scripts/verify.sh", "--project", cwd=target)
        shutil.rmtree(target / ".harness")
    runner = target / ("scripts/agent-loop.py" if ref == "006efb4" else ".harnessweaver-version")
    merged = runner.read_bytes()
    runner.write_text("later edit")
    edited = tree(target)
    assert "Rollback conflict" in migrate("--rollback", saved, ok=False)
    assert edited == tree(target)
    runner.write_bytes(merged)
    corrupt = tmp / "broken.json"
    corrupt.write_bytes(saved.read_bytes()[:20])
    assert "checksum" in migrate("--rollback", corrupt, ok=False)
    migrate("--rollback", saved)
    migrate("--rollback", saved)
    assert tree(target) == before
    task.write_text("TODO: unresolved")
    failing = tree(target)
    assert "RESTORED" in migrate("--apply", ok=False)
    assert tree(target) == failing
    verifier = target / "scripts/verify.sh"
    verifier.write_text("exit 0")
    conflicting = tree(target)
    assert "Conflicts" in migrate("--apply", ok=False)
    assert conflicting == tree(target)
    verifier.unlink()
    verifier.symlink_to(app)
    assert "Unsafe link" in migrate("--apply", ok=False)
    (source / "migration/baselines.zip").write_bytes(b"broken")
    assert "BLOCKED" in migrate("--apply", ok=False)
    print(ref, "migration and recovery passed")


def adoption(tmp):
    target = tmp / "existing"
    target.mkdir()
    def migrate(*args, **kwargs):
        return execute(sys.executable, "scripts/migrate-project.py", "--target", target, *args, **kwargs)

    def rollback(output):
        migrate("--rollback", output.split("BACKUP ")[1].splitlines()[0])

    (target / "AGENTS.md").write_text("Local approvals only")
    assert "Unrecognized" in migrate(ok=False)
    before = tree(target)
    fd = os.open(target, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_SH)
        assert "PREVIEW" in migrate("--adopt")
        assert "BLOCKED" in migrate("--adopt", "--apply", ok=False)
    finally:
        os.close(fd)
    assert tree(target) == before
    output = migrate("--adopt", "--modules", "guides", "--apply")
    manifest = target / ".harnessweaver-manifest.json"
    assert set(json.loads(manifest.read_text())["modules"]) == {"guides"}
    second = migrate("--adopt", "--modules", "loop", "--apply")
    assert set(json.loads(manifest.read_text())["modules"]) == {"loop", "guides"}
    rollback(second)
    assert set(json.loads(manifest.read_text())["modules"]) == {"guides"}
    assert not (target / "scripts").exists()
    rollback(output)
    assert not (target / "docs").exists()
    output = migrate("--adopt", "--apply")
    assert "BLOCKED" in execute(sys.executable, "scripts/agent-loop.py", cwd=target, ok=False)
    shutil.rmtree(target / ".harness")
    rollback(output)
    assert tree(target) == before
    (target / "scripts").mkdir()
    verifier = target / "scripts/verify.sh"
    verifier.write_text('echo invoked > called\ntest "$1" = "--all"\n')
    ignore = target / ".gitignore"
    ignore.write_text("!.harness/runs/\n")
    assert "negations" in migrate("--adopt", "--apply", ok=False)
    ignore.write_text("!.env.example\n")
    before = tree(target)
    output = migrate("--adopt", "--connect-verifier", "all", "--apply")
    assert not (target / "called").exists()
    assert "REVIEW_READY" in execute(sys.executable, "scripts/agent-loop.py", cwd=target)
    assert (target / "called").exists()
    shutil.rmtree(target / ".harness")
    (target / "called").unlink()
    (target / "config/local").write_text("keep")
    rollback(output)
    assert (target / "config/local").read_text() == "keep"
    (target / "config/local").unlink()
    assert tree(target) == before
    for name in ("scripts/init-project.sh", "config/init-project.example.env"):
        (target / name).write_bytes(subprocess.check_output(["git", "show", "e228fb8:" + name], cwd=ROOT))
    before = tree(target)
    output = migrate("--connect-verifier", "default", "--apply")
    assert "Detected 0.1.0" in output and not (target / ".harnessweaver-version").exists()
    assert json.loads((target / "config/harness.json").read_text())["checks"][0]["argv"] == ["bash", "scripts/verify.sh"]
    assert "NO CHANGES" in migrate()
    rollback(output)
    assert tree(target) == before
    print("Adoption, selective migration, verifier preservation and legacy detection passed")


with tempfile.TemporaryDirectory() as folder:
    adoption(Path(folder))


for revision in ("11e820c", "873fb33", "7ba81d2", "a6b40b4", "dc5f16d", "35b3273", "1881ea8", "fc8810c", "42e2fdf", "e3f55e9", "00afd81",
                 "e6ac600", "f5a1987", "7d4041a", "006efb4", "1a57ac1", "33923f4", "6f0c869", "01b7202", "2ccb8ec"):
    with tempfile.TemporaryDirectory() as folder:
        exercise(Path(folder), revision)
