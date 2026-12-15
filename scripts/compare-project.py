"""Inventory reusable scaffold files without writing to or running the target."""
import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("target", type=Path)
target = parser.parse_args().target.resolve()
root = Path(__file__).resolve().parents[1]
base = root / "templates/project"
if not target.is_dir() or target == root:
    parser.error("Choose an existing target project directory")

for source in sorted(base.rglob("*")) + [root / "scripts" / name for name in
                                        ("init-project.sh", "verify.sh")]:
    if not source.is_file():
        continue
    relative = source.relative_to(base if base in source.parents else root)
    local = target / relative
    if local.resolve() != local or (local.exists() and not local.is_file()):
        status = "CONFLICT"
    elif not local.exists():
        status = "MISSING"
    elif local.read_bytes() == source.read_bytes():
        status = "SAME"
    else:
        status = "REVIEW"
    print(status, relative)
