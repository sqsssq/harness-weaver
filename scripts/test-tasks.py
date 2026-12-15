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
    def specs(*args, ok=True):
        run = subprocess.run([sys.executable, "scripts/specs.py", *args], cwd=root,
                             text=True, capture_output=True)
        assert (run.returncode == 0) == ok, run
        return run.stdout + run.stderr

    proposal = root / "proposal.json"
    ledger = root / "docs/prd/changes.json"
    requirement = dict(text="Exact totals", checks=["acceptance"])
    delta = dict(id="C1", base=0, reason="Prevent rounding", add={"R1": requirement}, modify={}, remove=[])
    proposal.write_text(json.dumps(delta))
    assert json.loads(specs("preview", proposal))["coverage"]["R1"] == ["A", "B", "C"]
    assert not ledger.exists()
    specs("archive", proposal)
    saved = ledger.read_bytes()
    assert "stale" in specs("archive", proposal, ok=False)
    for change, error in [
        (dict(add={"R2": requirement}), "Uncovered"),
        (dict(remove=["R1"]), "unknown requirement"),
        (dict(modify={"R1": dict(text="New", checks=["missing"])}), "missing required"),
        (dict(remove=["R1"], modify={"R1": requirement}), "overlapping"),
    ]:
        proposal.write_text(json.dumps(dict(dict(delta, id="C2", base=1, add={}), **change)))
        assert error in specs("archive", proposal, ok=False)
        assert ledger.read_bytes() == saved
    proposal.write_text(json.dumps(dict(delta, id="C2", base=1, add={},
                                        modify={"R1": dict(requirement, text="Exact cents")})))
    specs("archive", proposal)
    assert json.loads(specs("show"))["requirements"]["R1"]["text"] == "Exact cents"
    assert len(json.loads(specs("history"))) == 2
    assert not json.loads(specs("analyze"))["errors"]
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    review_task = root / "docs/tasks/A.md"
    review_task.write_text(review_task.read_text().replace('"id": "A"', '"id": "A", "risk": "high"'))
    assert "author" in invoke("--task", "A", "--run", "risk", loop=True, ok=False)
    assert "REVIEW_READY" in invoke("--task", "A", "--run", "risk", "--author", "Alice", loop=True)
    invoke("set", "A", "Review Ready")
    assert "requires" in invoke("set", "A", "Approved", ok=False)
    cmd = [sys.executable, "scripts/review.py", "packet", "A", "risk"]
    packet = json.loads(subprocess.check_output(cmd, cwd=root))
    run = root / ".harness/runs/risk"
    review = run / "review.json"
    decision = dict(digest=packet["digest"], reviewer="Bob", decision="accept",
                    findings=[], acceptance={"R1": "Checked exact cents against acceptance log"})
    approval = ["set", "A", "Approved", "--review", "risk"]
    for override in (dict(reviewer=" alice "), dict(digest="wrong"), dict(findings=["rounding"]),
                     dict(acceptance={}), dict(decision="changes")):
        review.write_text(json.dumps(dict(decision, **override)))
        assert "BLOCKED" in invoke(*approval, ok=False)
    review.write_text(json.dumps(decision))
    log = run / "1/L2-unit/output.log"
    old = log.read_bytes()
    log.write_text("changed")
    assert "Evidence files changed" in invoke(*approval, ok=False)
    log.write_bytes(old)
    drift = root / "changed.txt"
    drift.write_text("change")
    assert "stale" in invoke(*approval, ok=False)
    drift.unlink()
    invoke(*approval)
    assert "Transition blocked" in invoke("set", "A", "Done", ok=False)
    for state in ("Committed", "Done"):
        invoke("set", "A", state)
    assert json.loads(invoke("next", "--json"))[0]["id"] == "B"
    invoke("set", "B", "Blocked")
    invoke("set", "B", "Ready")
    invoke("set", "C", "Cancelled")
    create("M", [])
    medium = root / "docs/tasks/M.md"
    medium.write_text(medium.read_text().replace('"id": "M"', '"id": "M", "risk": "medium"'))
    for key in ("M", "B"):
        invoke("set", key, "In Progress")
        invoke("set", key, "Review Ready")
    assert "requires" in invoke("set", "M", "Approved", ok=False)
    invoke("set", "B", "Approved")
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
