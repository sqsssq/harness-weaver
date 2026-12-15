# Verification evaluation, 2026-12-15

Two isolated generated projects on macOS used the v0.7.0 runner. Each case
ran directly and then as the only configured L2 command with a fresh run ID.
All three passed L0 and L2. Other levels were skipped. No upstream code was committed.

| Subject | Method | Direct | Runner |
| --- | --- | --- | --- |
| CPython 3.9.6 difflib | python3 -m doctest -v on the installed module | 75 passed | 75 passed, identical stdout |
| sindresorhus/escape-string-regexp a7f7dab | Node 22.14.0, three Unicode regex round trips and exact hyphen encoding | 4 passed | 4 passed, identical stdout |
| psf/requests 76dfda3 | Python 3.11, pytest tests/test_structures.py with source checkout first on sys.path | 24 passed | 24 passed |

For the Node probe, match the escaped input against itself using anchored Unicode
patterns for a spaced hyphen phrase, a single hyphen and the upstream metacharacter
sample. Check the hyphen encodes as a hex escape. These are custom assertions.

Requests initially failed to import under Python 3.9.6. Its checkout requires
3.10 or newer. Select the project's interpreter explicitly even when the runner
supports an older Python. Record runtime versions alongside results.

These checks establish command integration and evidence capture for selected
library cases. They do not measure developer productivity, unattended recovery,
visual quality or full upstream suite compatibility.

## 1.0 readiness review

The supported workflow covers empty-target generation, local verification, bounded
agent repairs, read-only checkpoint inspection and human-reviewed changes. The
upgrade comparison is advisory. Preserve project-owned content during manual merges.
Use Python 3.9+ on macOS or Linux for the optional runner. Run the template suite
before publishing and check both jobs on the release commit.

Recovery reads completed reports. It cannot restore lost files or resume a running
process. Git comparisons exclude ignored files and do not prove environment parity.
Recurring failures require human diagnosis. The skill validator checks metadata,
not live trigger accuracy. Long-duration production use remains unmeasured.
