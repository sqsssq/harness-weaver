"""Exercise historical projects, including a SQLite application, outside the checkout."""
import json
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
        rules.write_text(unchanged.replace("-> Run verification", "-> Require human sign-off before testing"))
        conflict = tree(target)
        assert "CONFLICT AGENTS.md" in migrate("--apply", ok=False)
        detail = migrate("--explain", ok=False)
        assert all(label in detail for label in ("<<<<<<< project", "||||||| baseline", ">>>>>>> incoming", "human sign-off"))
        assert tree(target) == conflict and not list(tmp.glob(".hw-backup-*"))
        rules.write_bytes(unchanged.replace("-> Review diff", "-> Review diff with owner").replace("\n", "\r\n").encode())
        ignore = target / ".gitignore"
        ignore.write_text(ignore.read_text() + "local.db\n")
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
    assert "PREVIEW" in migrate("--dry-run")
    assert before == tree(target)
    result = migrate("--apply")
    if ref == "35b3273":
        assert "RESOLVED AGENTS.md" in result and "RESOLVED .gitignore" in result
        assert b"Review diff with owner\r\n" in rules.read_bytes()
        assert "repair within the loop limits" in rules.read_text()
        assert "local.db\n/.harness/runs/" in ignore.read_text()
    saved = Path(result.split("BACKUP ")[1].splitlines()[0])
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


for revision in ("35b3273", "1881ea8", "fc8810c", "42e2fdf", "e3f55e9", "00afd81",
                 "e6ac600", "f5a1987", "7d4041a", "006efb4", "1a57ac1", "33923f4", "6f0c869", "01b7202"):
    with tempfile.TemporaryDirectory() as folder:
        exercise(Path(folder), revision)
