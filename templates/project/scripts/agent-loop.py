"""Run one verification round. The calling agent owns edits between rounds."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / ".harness/runs"
LIMITS = {"max_iterations", "max_repeated_failures", "max_no_progress", "timeout_seconds"}


def load_config():
    config = json.loads((ROOT / "config/harness.json").read_text())
    if not isinstance(config, dict) or set(config) - {"structure_argv", "verification"} != LIMITS | {"checks"}:
        raise ValueError("Expected checks and all loop limits")
    command = config.get("structure_argv")
    if command is not None and (not isinstance(command, list) or not command
                                or not all(isinstance(a, str) and a for a in command)):
        raise ValueError("Invalid structure_argv")
    for key in LIMITS:
        if type(config[key]) is not int or config[key] < 1:
            raise ValueError(f"Expected positive integer for {key}")
    if not isinstance(config["checks"], list):
        raise ValueError("checks must be an array")
    names = set()
    for check in config["checks"]:
        if not isinstance(check, dict) or set(check) - {"name", "level", "argv", "evidence", "junit"}:
            raise ValueError("Invalid check fields")
        name = check.get("name")
        argv = check.get("argv")
        if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", name) or name in names:
            raise ValueError("Check names must be unique identifiers")
        names.add(name)
        if check.get("level") not in ("L1", "L2", "L3", "L4", "L5"):
            raise ValueError(f"Invalid level for {name}")
        if not isinstance(argv, list) or not argv or not all(isinstance(a, str) and a for a in argv):
            raise ValueError(f"Invalid argv for {name}")
        files = check.get("evidence", [])
        if "junit" in check and isinstance(files, list):
            files = files + [check["junit"]]
        if not isinstance(files, list) or any(not isinstance(f, str) or not re.fullmatch(
                r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", f) for f in files):
            raise ValueError(f"Expected simple evidence filenames for {name}")
    return config


def validate_contract(contract):
    if not isinstance(contract, dict) or set(contract) - {"required", "optional"}:
        raise ValueError("Invalid verification contract")
    seen = set()
    for key in ("required", "optional"):
        names = contract.get(key, [])
        if not isinstance(names, list) or (key == "required" and not names):
            raise ValueError("Contract needs a nonempty required list")
        for name in names:
            if not isinstance(name, str) or not name.strip() or name in seen:
                raise ValueError("Invalid or duplicate contract check")
            seen.add(name)


def junit_results(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 16_000_000:
        raise ValueError("Missing or oversized JUnit report")
    xml = path.read_bytes()
    if b"<!DOCTYPE" in xml.upper() or b"\0" in xml:
        raise ValueError("Expected UTF-8 JUnit without a DTD")
    root = ET.fromstring(xml)
    if root.tag not in ("testsuite", "testsuites"):
        raise ValueError("Invalid JUnit root")
    cases = list(root.iter("testcase"))
    if not cases or any(not case.get("name") for case in cases):
        raise ValueError("JUnit report needs named test cases")
    failed = sorted(case.get("classname", "") + "/" + case.get("name") for case in cases
                    if case.find("failure") is not None or case.find("error") is not None)
    skipped = sum(case.find("skipped") is not None for case in cases)
    if not failed and (root.find(".//failure") is not None or root.find(".//error") is not None
                       or any(int(s.get(k, 0)) for s in root.iter() if s.tag in ("testsuite", "testsuites")
                              for k in ("errors", "failures"))):
        raise ValueError("JUnit reports failures without case details")
    return dict(total=len(cases), skipped=skipped, failed=failed)


def run_check(folder, timeout, level, name, argv, evidence=(), junit=None):
    work = folder / f"{level}-{name}"
    work.mkdir()
    result = dict(level=level, name=name, argv=argv, evidence=evidence, status="BLOCKED")
    with (work / "output.log").open("wb") as log:
        try:
            proc = subprocess.Popen(argv, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log,
                                    stderr=subprocess.STDOUT, start_new_session=True,
                                    env=dict(os.environ, HW_EVIDENCE_DIR=str(work), HW_CHECK_ACTIVE="1"))
            result["exit_code"] = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            result["reason"] = "timeout"
            return result
        except OSError as error:
            result["reason"] = str(error)
            return result
    missing = [f for f in evidence if f == "output.log" or (work / f).is_symlink()
               or not (work / f).is_file() or not (work / f).stat().st_size]
    if junit:
        try:
            result["junit"] = junit_results(work / junit)
        except (OSError, ValueError, ET.ParseError) as error:
            result["reason"] = str(error)
            return result
        if result["junit"]["failed"]:
            result.update(status="FAIL", reason=f"{len(result['junit']['failed'])} failing cases")
            return result
        if result["junit"]["skipped"]:
            result["reason"] = "JUnit contains skipped cases"
            return result
    if proc.returncode:
        result.update(status="FAIL", reason=f"exit {proc.returncode}")
    elif missing:
        result["reason"] = "missing evidence " + ", ".join(missing)
    else:
        result["status"] = "PASS"
    return result


def verify(folder, config):
    timeout = config["timeout_seconds"]
    command = config.get("structure_argv", ["bash", "scripts/verify.sh", "--strict-instance"])
    results = ([run_check(folder, timeout, "L0", "structure", command)] if command else
               [dict(level="L0", status="SKIPPED", reason="no scaffold gate configured")])
    for level in ("L1", "L2", "L3", "L4", "L5"):
        checks = [c for c in config["checks"] if c["level"] == level]
        if not checks or results[0]["status"] in ("FAIL", "BLOCKED"):
            results.append(dict(level=level, status="SKIPPED",
                                reason="L0 failed" if checks else "unconfigured"))
            continue
        for check in checks:
            results.append(run_check(folder, timeout, **check))
    if not config["checks"]:
        results.append(dict(level="project", status="BLOCKED", reason="no project checks configured"))
    contract = config.get("verification", {})
    for item in results:
        if item["level"] != "L0" and item.get("name") in contract.get("optional", []):
            item["optional"] = True
    configured = {c["name"] for c in config["checks"]}
    for key in ("required", "optional"):
        for name in contract.get(key, []):
            if name not in configured:
                results.append(dict(level="contract", name=name, reason="unconfigured",
                                    status="BLOCKED" if key == "required" else "SKIPPED"))
    return results


def decide(results, history, config):
    results = [r for r in results if not r.get("optional")]
    failures = sorted(r["name"] for r in results if r["status"] == "FAIL")
    cases = sorted(r["name"] + ":" + case for r in results if r["status"] == "FAIL"
                   for case in (r.get("junit", {}).get("failed") or ["*"]))
    previous = history[-1] if history else {}
    totals = {r["name"]: r["junit"]["total"] for r in results if "junit" in r}
    reduced = [name for name, count in totals.items() if count < previous.get("totals", {}).get(name, 0)]
    prior = previous.get("failed_cases", [])
    repeated = previous.get("repeated", 0) + 1 if cases == prior else 1
    best = previous.get("best", len(cases) + 1)
    stalled = previous.get("stalled", 0) + 1 if len(cases) >= best else 0
    if reduced or any(r["status"] == "BLOCKED" for r in results):
        decision = "BLOCKED"
    elif not failures:
        decision = "REVIEW_READY"
    elif len(history) + 1 >= config["max_iterations"]:
        decision = "MAX_ITERATIONS"
    elif repeated >= config["max_repeated_failures"]:
        decision = "REPEATED_FAILURE"
    elif stalled >= config["max_no_progress"]:
        decision = "NO_PROGRESS"
    else:
        decision = "RETRY"
    return dict(decision=decision, failures=failures, repeated=repeated, totals=totals, reduced=reduced,
                best=min(best, len(cases)), stalled=stalled, failed_cases=cases,
                resolved=[] if decision == "BLOCKED" else sorted(set(prior) - set(cases)),
                introduced=sorted(set(cases) - set(prior)))


def workspace(ignore_status=False):
    """Fingerprint tracked and nonignored files without staging anything."""
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, stderr=subprocess.DEVNULL)

    try:
        if git("rev-parse", "--show-prefix").strip():
            return None
        paths = git("ls-files", "-co", "--exclude-standard", "-z").split(b"\0")
        digest = hashlib.sha256()
        for raw in sorted(set(paths) - {b""}):
            if raw.startswith(b".harness/runs/"):
                continue
            path = ROOT / os.fsdecode(raw)
            digest.update(raw + b"\0")
            if path.is_symlink():
                digest.update(b"link" + os.fsencode(os.readlink(path)))
            elif path.is_file():
                digest.update(str(path.stat().st_mode).encode())
                if ignore_status and path.parent == ROOT / "docs/tasks" and path.suffix == ".md" and path.name not in ("README.md", "TASK_TEMPLATE.md"):
                    content = re.sub(rb"(?m)(^## Status\r?\n(?:\r?\n)*)(Draft|Ready|In Progress|Review Ready|Approved|Committed|Done)(?=\r?$)",
                                     rb"\1<status>", path.read_bytes(), count=1)
                    digest.update(content)
                    continue
                with path.open("rb") as stream:
                    for block in iter(lambda: stream.read(65536), b""):
                        digest.update(block)
            elif path.exists():
                return None
            else:
                digest.update(b"deleted")
        return digest.hexdigest()
    except (OSError, subprocess.CalledProcessError):
        return None


def resume(run, config):
    rounds = sorted((p for p in run.iterdir() if p.name.isdigit()), key=lambda p: int(p.name))
    if not rounds:
        raise ValueError("No checkpoint")
    latest = rounds[-1]
    if not (latest / "report.json").exists():
        raise ValueError(f"Interrupted round {latest.name}. Inspect partial logs before restarting.")
    report = json.loads((latest / "report.json").read_text())
    previous = report.get("workspace")
    current = workspace(ignore_status=True)
    state = "UNKNOWN" if not previous or not current else ("MATCH" if previous == current else "CHANGED")
    print("Checkpoint", latest, report["decision"])
    print("Workspace", state)
    if state == "MATCH" and report.get("raw_workspace", previous) != workspace():
        print("Task status changed. Review the current task status.")
    print("Remaining rounds", max(0, report["config"]["max_iterations"] - int(latest.name)))
    print("Next action", report.get("next_action") or "Review the latest report and task criteria")
    for r in report["results"]:
        print(r["level"], r.get("name", ""), r["status"], r.get("reason", ""))
    if config != report["config"] or state != "MATCH":
        raise ValueError("Reconcile current files and configuration before using previous evidence")


def retrospective():
    groups = {}
    for path in sorted(RUNS.glob("*/*/report.json")):
        try:
            results = json.loads(path.read_text())["results"]
            for item in results:
                if item["status"] in ("FAIL", "BLOCKED"):
                    key = (item["level"], item.get("name", "configuration"), item["status"])
                    groups.setdefault(key, []).append(str(path.parent.relative_to(RUNS)))
        except (OSError, ValueError, KeyError, TypeError) as error:
            print("Unreadable report", path, error, file=sys.stderr)
    for key, rounds in sorted(groups.items()):
        if len(rounds) >= 2:
            print(*key, len(rounds), "rounds", ", ".join(rounds))
    if not any(len(rounds) >= 2 for rounds in groups.values()):
        print("No recurring failures found in readable reports.")


def main():
    if os.environ.get("HW_CHECK_ACTIVE") == "1":
        raise ValueError("Recursive project verification")
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--run", help="unique task attempt ID, reused across repairs")
    mode.add_argument("--resume", help="inspect the last round without running checks")
    mode.add_argument("--retrospective", action="store_true", help="summarize recurring failures")
    parser.add_argument("--next-action", default="", help="short handoff note for this round")
    parser.add_argument("--author", help="implementer identifier for independent review")
    binding = parser.add_mutually_exclusive_group()
    binding.add_argument("--contract", type=Path, help="JSON with required and optional check names")
    binding.add_argument("--task", help="use a managed Markdown task's verification contract")
    args = parser.parse_args()
    if args.retrospective:
        return retrospective()
    config = load_config()
    if "verification" in config:
        validate_contract(config["verification"])
    if args.task:
        if not (ROOT / "scripts/tasks.py").is_file():
            raise ValueError("Install the tasks module first")
        sys.dont_write_bytecode = True
        import tasks
        task = tasks.load().get(args.task)
        if not task or "verification" not in task:
            raise ValueError("Unknown task or missing verification contract")
        if not args.resume and not tasks.eligible(task):
            raise ValueError("Task blocked or not ready")
        config["task"] = args.task
        if args.author and args.author.strip():
            config["author"] = args.author.strip()
        if task.get("risk") == "high" and not config.get("author"):
            raise ValueError("High risk requires --author")
    if args.contract or args.task:
        contract = task["verification"] if args.task else json.loads(args.contract.read_text())
        validate_contract(contract)
        defaults = config.get("verification", {})
        required = set(defaults.get("required", [])) | set(contract["required"])
        optional = set(defaults.get("optional", [])) | set(contract.get("optional", []))
        config["verification"] = dict(required=sorted(required), optional=sorted(optional - required))
    identifier = args.run if args.run is not None else args.resume
    if identifier is not None and not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", identifier):
        raise ValueError("Invalid run ID")
    if args.resume is not None:
        return resume(RUNS / args.resume, config)
    RUNS.mkdir(parents=True, exist_ok=True)
    history = []
    if args.run is None:
        run = Path(tempfile.mkdtemp(prefix="verify-", dir=RUNS))
    else:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", args.run):
            raise ValueError("Invalid run ID")
        run = RUNS / args.run
        run.mkdir(exist_ok=True)
        for i in range(1, len(list(run.iterdir())) + 1):
            report = json.loads((run / str(i) / "report.json").read_text())
            if report["config"] != config or report["decision"] != "RETRY":
                raise ValueError("Run closed or config changed. Review before starting a new run.")
            history.append(report)
    folder = run / str(len(history) + 1)
    folder.mkdir()
    print(f"Evidence directory {folder}", flush=True)
    before = workspace() if args.run else None
    results = verify(folder, config)
    after = workspace() if args.run else None
    if before != after:
        results.append(dict(level="workspace", status="BLOCKED",
                            reason="workspace changed during verification"))
    summary = decide(results, history, config)
    if summary["reduced"]:
        results.append(dict(level="contract", status="BLOCKED", reason="JUnit case count decreased", checks=summary["reduced"]))
    if args.run is None and summary["failures"] and summary["decision"] != "BLOCKED":
        summary["decision"] = "FAIL"
    report = dict(config=config, results=results, raw_workspace=after,
                  workspace=workspace(ignore_status=True) if after else None,
                  next_action=args.next_action, **summary)
    if args.task:
        report["artifacts"] = {}
        for path in sorted(folder.rglob("*")):
            if path.is_symlink():
                raise ValueError("Linked evidence")
            if path.is_file():
                digest = hashlib.sha256()
                with path.open("rb") as stream:
                    for block in iter(lambda: stream.read(65536), b""):
                        digest.update(block)
                report["artifacts"][str(path.relative_to(folder))] = digest.hexdigest()
    pending = folder / "report.tmp"
    pending.write_text(json.dumps(report, indent=2) + "\n")
    pending.replace(folder / "report.json")
    for r in results:
        print(r["level"], r.get("name", ""), r["status"], r.get("reason", ""), "optional" if r.get("optional") else "")
    if summary["failed_cases"] or summary["resolved"]:
        print("Failures", len(summary["failed_cases"]), "resolved", len(summary["resolved"]), "new", len(summary["introduced"]))
    print(summary["decision"])
    return {"REVIEW_READY": 0, "RETRY": 1}.get(summary["decision"], 2)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"BLOCKED {error}", file=sys.stderr)
        sys.exit(2)
