"""Exercise the generated runner inside test-template.sh's disposable project."""
import json
import os
from pathlib import Path
import subprocess
import sys

project = Path(sys.argv[1]).resolve()
if not project.name == "generated-project" or not project.parent.name.startswith("harness-weaver-test."):
    raise SystemExit("Run through scripts/test-template.sh")
os.chdir(project)
config = Path("config/harness.json")
defaults = json.loads(config.read_text())


def configure(*checks, **limits):
    config.write_text(json.dumps(dict(defaults, checks=checks, **limits)))


def check(name, code, **kwargs):
    return dict(name=name, level="L2", argv=[sys.executable, "-B", "-c", code], **kwargs)


def expect(run, status, code, *extra):
    cmd = ([sys.executable, "scripts/agent-loop.py", "--run", run] if run else
           ["bash", "scripts/verify.sh", "--project"])
    result = subprocess.run(cmd + list(extra), capture_output=True, text=True, timeout=15)
    output = result.stdout + result.stderr
    if result.returncode != code or status not in output.splitlines()[-1]:
        raise AssertionError((cmd, status, result.returncode, output))
    print(run or "project", status)


expect(None, "BLOCKED", 2)
subprocess.run(["git", "init", "-q"], check=True)


def resume(run, expected, code):
    result = subprocess.run([sys.executable, "scripts/agent-loop.py", "--resume", run],
                            capture_output=True, text=True)
    assert result.returncode == code and expected in result.stdout + result.stderr, result


resume("absent", "BLOCKED", 2)
task = Path("docs/tasks/check.md")
task.write_text("## Status\n\nIn Progress\n\n## Acceptance Criteria\nExact cents\n")
unit = check("sum", "from sample import add\nassert add(2, 3) == 5")
source = Path("sample.py")
source.write_text("def add(a,b): return a-b\n")
configure(unit)
expect(None, "FAIL", 2)
expect("fix", "RETRY", 1)
resume("fix", "Remaining rounds 7", 0)
assert "AssertionError" in Path(".harness/runs/fix/1/L2-sum/output.log").read_text()
source.write_text("def add(a,b): return a+b\n")
resume("fix", "Workspace CHANGED", 2)
expect("fix", "REVIEW_READY", 0)
resume("fix", "REVIEW_READY", 0)
task.write_text(task.read_text().replace("In Progress", "Review Ready"))
resume("fix", "Task status changed", 0)
task.write_text(task.read_text().replace("Exact cents", "Rounded dollars"))
resume("fix", "Workspace CHANGED", 2)
Path(".harness/runs/interrupted/1").mkdir(parents=True)
resume("interrupted", "Interrupted", 2)
expect("fix", "BLOCKED", 2)
expect(None, "REVIEW_READY", 0)
report = json.loads(Path(".harness/runs/fix/2/report.json").read_text())
assert [r["status"] for r in report["results"]] == ["PASS", "SKIPPED", "PASS"] + ["SKIPPED"] * 3

bad = check("broken", "raise SystemExit(1)")
configure(bad, max_iterations=1)
expect("limit", "MAX_ITERATIONS", 2)
configure(bad)
expect("repeat", "RETRY", 1)
expect("repeat", "RETRY", 1)
expect("repeat", "REPEATED_FAILURE", 2)
summary = subprocess.check_output([sys.executable, "scripts/agent-loop.py", "--retrospective"], text=True)
assert "L2 broken FAIL" in summary and "repeat/3" in summary and "AssertionError" not in summary
configure(bad, max_no_progress=1)
expect("stall", "RETRY", 1)
expect("stall", "NO_PROGRESS", 2)
configure(unit)
expect("stall", "BLOCKED", 2)
configure(check("slow", "import time; time.sleep(30)"), timeout_seconds=1)
expect("slow", "BLOCKED", 2)
assert "timeout" in Path(".harness/runs/slow/1/report.json").read_text()
configure(dict(level="L1", name="missing", argv=["./nonexistent-tool"]))
expect(None, "BLOCKED", 2)
artifact = check("artifact", "import os, pathlib\nif pathlib.Path('emit').exists():\n"
                 "    (pathlib.Path(os.environ['HW_EVIDENCE_DIR'])/'proof.txt').write_text('ok')",
                 evidence=["proof.txt"])
configure(artifact, bad)
Path("emit").touch()
expect("proof", "RETRY", 1)
Path("emit").unlink()
expect("proof", "BLOCKED", 2)
assert "missing evidence" in Path(".harness/runs/proof/2/report.json").read_text()
configure(unit, unit)
expect(None, "BLOCKED", 2)
configure(dict(level="L3", name="recursive", argv=["bash", "scripts/verify.sh", "--project"]))
expect("nested", "RETRY", 1)
assert "Recursive project verification" in Path(".harness/runs/nested/1/L3-recursive/output.log").read_text()
configure(unit, max_iterations=0)
expect(None, "BLOCKED", 2)
configure(check("drift", "open('edited.txt', 'w').close()"))
expect("drift", "BLOCKED", 2)
assert "workspace changed" in Path(".harness/runs/drift/1/report.json").read_text()
configure(unit, verification={"required": ["sum", "acceptance"]})
expect("missing-acceptance", "BLOCKED", 2)
configure(unit, bad)
Path("contract.json").write_text(json.dumps(dict(required=["sum"], optional=["broken"])))
expect("advisory", "REVIEW_READY", 0, "--contract", "contract.json")
configure(unit, bad, verification=dict(required=["broken"]))
expect("mandatory", "RETRY", 1, "--contract", "contract.json")
configure(check("suite", """import os, pathlib
pathlib.Path(os.environ['HW_EVIDENCE_DIR'], 'suite.xml').write_bytes(pathlib.Path('suite-input').read_bytes())
""", junit="suite.xml"))


def suite(failing, count=12):
    cases = [f'<testcase name="test{i}">' + ('<failure/>' if i < failing else '') +
             '</testcase>' for i in range(count)]
    Path("suite-input").write_text("<testsuite>" + "".join(cases) + "</testsuite>")


for attempt, failed in enumerate((12, 4, 1, 0), 1):
    suite(failed)
    expect("progress", "RETRY" if failed else "REVIEW_READY", int(bool(failed)))
    result = json.loads(Path(f".harness/runs/progress/{attempt}/report.json").read_text())
    assert len(result["failed_cases"]) == failed
    if attempt == 2:
        assert len(result["resolved"]) == 8
suite(2)
expect("shrink", "RETRY", 1)
suite(0, 1)
expect("shrink", "BLOCKED", 2)
for index, xml in enumerate(("<broken", "<testsuite/>", '<testsuite><testcase name="a"><skipped/></testcase></testsuite>')):
    Path("suite-input").write_text(xml)
    expect(f"badxml{index}", "BLOCKED", 2)
configure(check("guard", "open('unexpected', 'w').close()"))
Path("docs/invalid.md").write_text("TODO: unresolved\n")
expect(None, "FAIL", 2)
assert not Path("unexpected").exists()
print("Agent loop regression tests passed.")
