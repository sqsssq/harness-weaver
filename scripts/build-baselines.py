"""Maintainer command. Rebuild or compare the offline migration data with Git."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import zipfile

migration = runpy.run_path(str(Path(__file__).with_name("migrate-project.py")))
index = {}
entries = {}
for version in migration["HISTORY"]:
    index[version] = {}
    for name, data in migration["from_git"](version):
        digest = None
        if data is not None:
            digest = hashlib.sha256(data).hexdigest()
            entries[digest] = data
        index[version][name] = digest
entries["index.json"] = json.dumps(index, sort_keys=True).encode()
entries["legacy.json"] = json.dumps({
    name: hashlib.sha256(subprocess.check_output(
        ["git", "show", "e228fb8:" + name], cwd=migration["ROOT"])).hexdigest()
    for name in ("scripts/init-project.sh", "config/init-project.example.env")
}, sort_keys=True).encode()
path = migration["BUNDLE"]
if sys.argv[1:] == ["--check"]:
    with zipfile.ZipFile(path) as bundle:
        if {name: bundle.read(name) for name in bundle.namelist()} != entries:
            sys.exit("Migration baselines differ from Git")
elif len(sys.argv) == 1:
    path.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(path, "w") as bundle:
        for name, data in sorted(entries.items()):
            bundle.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
else:
    sys.exit("Usage: python3 scripts/build-baselines.py [--check]")
print(len(index), "baselines,", len(entries) - 1, "unique files")
