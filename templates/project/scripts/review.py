"""Generate review packets and check separately authored decisions against fresh evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode = True
import specs
import tasks

ROOT = tasks.TASKS.parents[1]
RUNS = ROOT / ".harness/runs"


def packet(task, run_id):
    if not tasks.IDENT.fullmatch(run_id):
        raise ValueError("Invalid run ID")
    run = RUNS / run_id
    if run.resolve() != run or not run.is_dir():
        raise ValueError("Missing or linked run")
    rounds = sorted((p for p in run.iterdir() if p.name.isdigit()), key=lambda p: int(p.name))
    if not rounds or rounds[-1].resolve() != rounds[-1]:
        raise ValueError("Missing or linked verification round")
    folder = rounds[-1]
    if (folder / "report.json").is_symlink():
        raise ValueError("Linked report")
    report = specs.read(folder / "report.json")
    config = report["config"]
    if report["decision"] != "REVIEW_READY" or config.get("task") != task["id"]:
        raise ValueError("Expected passing verification for this task")
    loop = runpy.run_path(str(ROOT / "scripts/agent-loop.py"))
    fingerprint = loop["workspace"](ignore_status=True)
    if not fingerprint or fingerprint != report.get("workspace"):
        raise ValueError("Missing or stale workspace evidence. Verify in a Git root.")
    history, requirements = specs.current()
    checks = task.get("verification", {}).get("required", [])
    if not checks or not task["requirements"]:
        raise ValueError("Review needs task requirements and required checks")
    risk = task.get("risk", "low")
    if risk == "high" and not history:
        raise ValueError("High risk requires archived requirements")
    mapped = {}
    for key in task["requirements"]:
        if history and key not in requirements:
            raise ValueError("Unknown requirement " + key)
        req = requirements.get(key, dict(text=key, checks=checks))
        if not set(req["checks"]) <= set(checks):
            raise ValueError("Missing task checks for " + key)
        mapped[key] = req

    passed = {r["name"] for r in report["results"] if r["status"] == "PASS" and r["level"] != "L0"}
    if not set(checks) <= passed or any(r["status"] in ("FAIL", "BLOCKED") and not r.get("optional")
                                       for r in report["results"]):
        raise ValueError("Incomplete verification evidence")
    artifacts = {}
    for path in sorted(folder.rglob("*")):
        if path.is_symlink():
            raise ValueError("Linked evidence")
        if path.is_file():
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(65536), b""):
                    digest.update(block)
            artifacts[str(path.relative_to(folder))] = digest.hexdigest()
    if "artifacts" not in report or artifacts != report["artifacts"] | {"report.json": artifacts["report.json"]}:
        raise ValueError("Evidence files changed since verification")
    result = dict(task=task["id"], run=run_id, round=folder.name, risk=risk,
                  author=config.get("author"), requirements=mapped, workspace=fingerprint,
                  evidence=artifacts, results=report["results"])
    result["digest"] = hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()
    return result


def validate(task, run_id):
    evidence = packet(task, run_id)
    path = RUNS / run_id / "review.json"
    if path.is_symlink():
        raise ValueError("Linked review")
    review = specs.read(path)
    if not isinstance(review, dict) or review.get("digest") != evidence["digest"]:
        raise ValueError("Review does not match packet")
    reviewer = review.get("reviewer")
    if not isinstance(reviewer, str) or not reviewer.strip():
        raise ValueError("Missing reviewer")
    author = evidence["author"]
    if evidence["risk"] == "high" and (not author or reviewer.strip().casefold() == author.strip().casefold()):
        raise ValueError("Independent reviewer required")
    if review.get("decision") != "accept" or review.get("findings") != []:
        raise ValueError("Resolve findings and request review again")
    notes = review.get("acceptance")
    if not isinstance(notes, dict) or set(notes) != set(evidence["requirements"]):
        raise ValueError("Review every requirement")
    for key, note in notes.items():
        if not isinstance(note, str) or not note.strip():
            raise ValueError("Missing observation for " + key)
    return evidence["digest"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["packet", "check"])
    parser.add_argument("task")
    parser.add_argument("run")
    args = parser.parse_args()
    task = tasks.load()[args.task]
    if args.action == "packet":
        print(json.dumps(packet(task, args.run), ensure_ascii=False, indent=2))
    else:
        print("Review accepted", validate(task, args.run))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, AttributeError) as error:
        sys.exit(f"BLOCKED {error}")
