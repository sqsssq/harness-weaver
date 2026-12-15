"""Run one verification round. The calling agent owns edits between rounds."""
import argparse
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / ".harness/runs"
LIMITS = {"max_iterations", "max_repeated_failures", "max_no_progress", "timeout_seconds"}


def load_config():
    config = json.loads((ROOT / "config/harness.json").read_text())
    if not isinstance(config, dict) or set(config) != LIMITS | {"checks"}:
        raise ValueError("Expected checks and all loop limits")
    for key in LIMITS:
        if type(config[key]) is not int or config[key] < 1:
            raise ValueError(f"Expected positive integer for {key}")
    if not isinstance(config["checks"], list):
        raise ValueError("checks must be an array")
    names = set()
    for check in config["checks"]:
        if not isinstance(check, dict) or set(check) - {"name", "level", "argv", "evidence"}:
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
        if not isinstance(files, list) or any(not isinstance(f, str) or not re.fullmatch(
                r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", f) for f in files):
            raise ValueError(f"Expected simple evidence filenames for {name}")
    return config


def run_check(folder, timeout, level, name, argv, evidence=()):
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
    if proc.returncode:
        result.update(status="FAIL", reason=f"exit {proc.returncode}")
    elif missing:
        result["reason"] = "missing evidence " + ", ".join(missing)
    else:
        result["status"] = "PASS"
    return result


def verify(folder, config):
    timeout = config["timeout_seconds"]
    results = [run_check(folder, timeout, "L0", "structure",
                         ["bash", "scripts/verify.sh", "--strict-instance"])]
    for level in ("L1", "L2", "L3", "L4", "L5"):
        checks = [c for c in config["checks"] if c["level"] == level]
        if not checks or results[0]["status"] != "PASS":
            results.append(dict(level=level, status="SKIPPED",
                                reason="L0 failed" if checks else "unconfigured"))
            continue
        for check in checks:
            results.append(run_check(folder, timeout, **check))
    if not config["checks"]:
        results.append(dict(level="project", status="BLOCKED", reason="no project checks configured"))
    return results


def decide(results, history, config):
    failures = sorted(r["name"] for r in results if r["status"] == "FAIL")
    previous = history[-1] if history else {}
    repeated = previous.get("repeated", 0) + 1 if failures == previous.get("failures") else 1
    best = previous.get("best", len(failures) + 1)
    stalled = previous.get("stalled", 0) + 1 if len(failures) >= best else 0
    if any(r["status"] == "BLOCKED" for r in results):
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
    return dict(decision=decision, failures=failures, repeated=repeated,
                best=min(best, len(failures)), stalled=stalled)


def main():
    if os.environ.get("HW_CHECK_ACTIVE") == "1":
        raise ValueError("Recursive project verification")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", help="unique task attempt ID, reused across repairs")
    args = parser.parse_args()
    config = load_config()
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
    results = verify(folder, config)
    summary = decide(results, history, config)
    if args.run is None and summary["failures"] and summary["decision"] != "BLOCKED":
        summary["decision"] = "FAIL"
    report = dict(config=config, results=results, **summary)
    (folder / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    for r in results:
        print(r["level"], r.get("name", ""), r["status"], r.get("reason", ""))
    print(summary["decision"])
    return {"REVIEW_READY": 0, "RETRY": 1}.get(summary["decision"], 2)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"BLOCKED {error}", file=sys.stderr)
        sys.exit(2)
