"""Test scheduling in a copy of the generated project."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def invoke(*args, ok=True, loop=False):
    cmd = [sys.executable, "scripts/agent-loop.py" if loop else "scripts/tasks.py", *args]
    result = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
    if (result.returncode == 0) != ok:
        raise AssertionError((args, result.stdout, result.stderr))
    return result.stdout + result.stderr if not ok else result.stdout


def create(key, deps, priority="medium", filename=None):
    meta = dict(id=key, depends_on=deps, priority=priority, requirements=["R1"],
                verification={"required": ["unit", "acceptance"]})
    path = root / "docs/tasks" / ((filename or key) + ".md")
    path.write_text("## Status\n\nReady\n\n~~~harness-task\n" + json.dumps(meta) + "\n~~~\n")
    return path


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp) / "project"
    shutil.copytree(sys.argv[1], root)
    assert json.loads(invoke("status", "--json")) == []
    create("A", [], "low")
    create("B", ["A"], "high")
    create("C", [])
    assert [t["id"] for t in json.loads(invoke("ready", "--json"))] == ["C", "A"]
    assert json.loads(invoke("blocked", "--json"))[0]["waiting_for"] == ["A"]
    assert "Transition blocked" in invoke("set", "B", "In Progress", ok=False)
    assert "Task blocked" in invoke("--task", "B", loop=True, ok=False)
    invoke("set", "A", "In Progress")
    assert json.loads(invoke("next", "--json"))[0]["id"] == "A"
    config = root / "config/harness.json"
    data = json.loads(config.read_text())
    for name in ("unit", "acceptance"):
        data["checks"].append(dict(level="L2", name=name, argv=[sys.executable, "-c", "pass"]))
        config.write_text(json.dumps(data))
        if name == "unit":
            assert "BLOCKED" in invoke("--task", "A", loop=True, ok=False)
    assert "REVIEW_READY" in invoke("--task", "A", "--run", "task-A", loop=True)
    assert "Transition blocked" in invoke("set", "A", "Done", ok=False)
    for state in ("Review Ready", "Approved", "Committed", "Done"):
        invoke("set", "A", state)
    assert json.loads(invoke("next", "--json"))[0]["id"] == "B"
    invoke("set", "B", "Blocked")
    invoke("set", "B", "Ready")
    invoke("set", "C", "Cancelled")
    create("D", ["C"])
    assert "D Ready" in invoke("blocked")
    duplicate = create("B", [], filename="duplicate")
    assert "duplicate" in invoke("status", ok=False)
    duplicate.unlink()
    create("E", ["missing"])
    assert "Unknown dependency" in invoke("next", ok=False)
    create("E", ["B"])
    create("B", ["E"])
    assert "cycle" in invoke("ready", ok=False)
    print("Task engine and task-bound contracts passed")
