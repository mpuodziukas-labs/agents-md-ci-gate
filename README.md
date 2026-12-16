# agents-md-ci-gate

Shows: AGENTS.md rules enforced mechanically against planted bad changes in synthetic diffs. No agentic coding tool is run or measured here. Verify: `python3 evaluate.py`.

<!-- if-then:begin sha=9f06d9ac -->
Refuses a change that breaks a rule written in AGENTS.md and names the rule.

| if | then | expect |
|---|---|---|
| you want to see the bundled bad change bad-05 (a planted hardcoded password) refused | run `bash scripts/planted-demo.sh` | exit 1, last lines below |

```text
no-hardcoded-password: src/db.py adds a line matching (?i)password\s*=\s*["'][^"']+["']
```

| caught | limit |
|---|---|
| rule no-hardcoded-password matched on src/db.py | Prose rules in AGENTS.md are not machine-checked, and a required test means a path pattern matched, not that the test exercises the change. |

Exit 1 here is the gate holding this repo's own planted cases. It does not grade any other result.
<!-- if-then:end -->

Requirements: `evaluate.py` and `agents-lint` need only Python 3 and its standard library. The tests and `mutants.py` need pytest, installed from the hash-locked `requirements-dev.txt`.

Where this fits: OWASP LLM Top 10 2025 LLM06 Excessive Agency; NIST AI RMF function GOVERN. Sources in SOURCES.md.

Teams adopting agentic coding tools need their AGENTS.md rules enforced mechanically in CI. A change that breaks a rule then fails the build. Nobody has to rely on the agent or the reviewer remembering it.

`agents-lint` reads a fenced rules block in `AGENTS.md` and a unified diff, prints one line per violation, and exits 1 on any. Rule kinds: forbidden paths, a required test for each source change, forbidden added content (secret pattern), commit subject format, and a file-count limit. Python 3 standard library only, no network, no model call.

## Ticket

| Field | Value |
|---|---|
| Ticket | agents-md-ci-gate 2026-10-25 |
| Status | LIVE |
| Severity of a false pass | A change that edits a forbidden path, adds source without a test, adds a hardcoded password, breaks the commit subject format or exceeds the file limit is merged because the gate exited zero, so a rule the team wrote down is not actually enforced. |
| Scope (in) | A static check of a unified diff and a commit message against the fenced rules block in the repository instruction file AGENTS.md, plus the synthetic bad and good fixtures that prove each rule fires and each clean change passes. |
| Out of scope | Code quality, correctness, intent, renames, binary files, submodules and the prose rules in AGENTS.md (see Limitations). |
| Owner | Michael Puodziukas, michael@puodziukas.dev |
| Opened | 2026-10-10 |
| Oracle | `python3 evaluate.py`, last line `good changes passed: 2/2`; `python3 mutants.py`, last line `mutants killed 18/18` |
| Dependencies | Runtime: Python 3 standard library only. Test: pytest (also needed by mutants.py). |
| Supported platforms | macOS (both oracles measured here, rc=0); Linux: `.github/workflows/ci.yml` targets the ubuntu-latest runner, but no Linux run was made for this README, so Linux is not measured. |

## Selftest

`make selftest` runs the planted-bug check: each planted bug must make the tests fail.

## Quick start

```bash
python3 -m pip install --require-hashes -r requirements-dev.txt   # pytest, needed by mutants.py
python3 evaluate.py
python3 mutants.py   # copies the repo and runs the tests once per mutant (one test run takes about 10 s here, so expect it to be slow)
```

## Run the oracle

```
python3 evaluate.py
```

Output:

<!-- results:start -->
```text
bad-01-prod-edit               expect no-prod-edits          -> PASS (exit 1)
bad-02-env-file                expect no-env-files           -> PASS (exit 1)
bad-03-rule-self-edit          expect no-rule-self-edit      -> PASS (exit 1)
bad-04-src-without-test        expect tests-required         -> PASS (exit 1)
bad-05-hardcoded-password      expect no-hardcoded-password  -> PASS (exit 1)
bad-06-bad-commit-subject      expect commit-format          -> PASS (exit 1)
bad-07-too-many-files          expect small-change           -> PASS (exit 1)
good-01-src-with-test          expect OK                     -> PASS (exit 0)
good-02-docs-only              expect OK                     -> PASS (exit 0)
bad changes caught: 7/7
good changes passed: 2/2
```
<!-- results:end -->

Each fixture under `fixtures/` is a synthetic change (`change.diff`, `message.txt`, `expect.txt`). Every bad change must exit 1 and name its rule; every good change must exit 0 with no output. In CI, run it on a real change with `git log -1 --format=%B > msg.txt; git diff origin/main...HEAD | ./agents-lint --rules AGENTS.md --diff - --message msg.txt`. Without `--message` the commit-subject rule does not run; the diff rules do.

Tests: `python3 -m pytest -q` checks four things. The block between `results:start` and `results:end` equals the `python3 evaluate.py` output. The exit-code contract holds. Zero rules fails closed (exit 2). Dropping a rule from `AGENTS.md` makes its fixture slip through.

## Normal procedure

1. From the repo root run `python3 evaluate.py`. It runs `agents-lint` once for every directory under `fixtures/`, prints one row each, and exits with code zero only when every row passes.
2. Read the rows. A row for a bad fixture passes when the linter exits with code one and names the rule written in that fixture's `expect.txt`. A row for a good fixture passes when the linter exits with code zero and prints nothing. The two lines at the end count the bad changes caught and the good changes passed. Each count must be equal on both sides of the slash.
3. PASS means every row reads `PASS` and the last line reads as quoted here:

```text
good changes passed: 2/2
```

4. Run `python3 mutants.py` to prove the tests can fail. It copies the repo to a temporary directory. It applies each planted edit to `agents-lint` or to the rules block of `AGENTS.md`. It requires `tests/test_proof.py` to go red. PASS ends with `mutants killed 18/18`.

Lint one fixture yourself: `./agents-lint --rules AGENTS.md --diff fixtures/bad-04-src-without-test/change.diff` (exit 0 clean, 1 violations, 2 usage error or no rules).

## Abnormal procedure

| Symptom | Cause | Action | Oracle |
|---|---|---|---|
| `evaluate.py` exits with code one and a row reads `FAIL` | A rule in the `AGENTS.md` block no longer fires on its bad fixture, or a good fixture now trips a rule, or `agents-lint` changed | Run `./agents-lint` on that fixture's `change.diff` and `message.txt` and compare the printed rule with `expect.txt` | `python3 evaluate.py` |
| `agents-lint` exits with code two and prints that no rules were found | The rules file has no fenced block tagged `agents-lint`, or the path given to `--rules` is wrong | Restore the fenced block, or pass the right path; zero rules fails closed on purpose | `./agents-lint --rules AGENTS.md --diff fixtures/good-02-docs-only/change.diff` |
| `agents-lint` exits with code two and names an unknown rule kind | A rule line in the block uses a kind other than forbid-path, require-paired, forbid-added, commit-message or max-files | Correct the kind on that line | `./agents-lint --rules AGENTS.md --diff fixtures/good-02-docs-only/change.diff` |
| `mutants.py` prints a LIVE line | A flipped decision or weakened rule that the tests do not detect, which is a gap in `tests/test_proof.py` | Add or tighten a test or a fixture until that line prints RED | `python3 mutants.py` |
| `mutants.py` prints `control FAIL` or `pattern matched` | The unmodified tests fail in the copy (for example pytest is missing), or the source line a mutant targets has moved | Run `python3 -m pip install --require-hashes -r requirements-dev.txt`, or update the pattern in `mutants.py` | `python3 mutants.py` |

## Emergency procedure

The gate printed PASS but a change that broke a written rule was merged.

1. Freeze: stop treating a green run of this gate as permission to merge. Require a human review of every change until the gap is closed. Record the repo commit and the change that slipped through.
2. Replay: save that change's diff and commit message as a new directory under `fixtures/` with an `expect.txt` that names the rule it should trip. Run `./agents-lint` on it. If it exits with code zero, add or fix the rule line in the `AGENTS.md` block. That file is itself protected by the self-edit rule, so land the edit as a reviewed exception. Then add a mutant for it to `mutants.py`. Then run `python3 evaluate.py` and `python3 mutants.py` and expect the last lines quoted under Test and mutation evidence.
3. Tell: the owner (michael@puodziukas.dev) and every team whose CI runs this gate. Name the missing rule and the Limitations item that covers it.

## Honesty Statement

Synthetic fixtures written for this repo. No real repository, customer or production change was used. The counts above are the output of the command above, nothing more.

## Limitations

- Enforces the rules written in `AGENTS.md`; it does not judge code quality, correctness or intent.
- "Required test" means a changed file matches a path pattern, not that the test exercises the change.
- Parses unified diff headers and added lines only; renames, binary files and submodules are not modeled.
- The prose rules in `AGENTS.md` are not machine-checked.
- The first commits (2026-10-10) have no recorded oracle output, so the state before 2026-10-25 was not measured.

## Architecture

| Path | Role |
|---|---|
| `agents-lint` | Linter: reads the fenced rules block and a unified diff, prints one line per violation |
| `AGENTS.md` | The rules file the gate enforces: a fenced rules block plus prose rules |
| `evaluate.py` | The oracle: runs the linter on every fixture and prints one row each plus two counts |
| `mutants.py` | Mutation check: edits copies of the linter and the rules block and requires red tests |
| `tests/test_proof.py` | Proof tests: README matches output, exit codes, fail closed on zero rules, dropped rule slips through |
| `fixtures/` | Synthetic bad and good changes with expected outcomes |

Data flow:

1. `evaluate.py` lists the directories under `fixtures/` in sorted order.
2. For each one it runs `agents-lint` with the rules in `AGENTS.md`, the fixture's `change.diff` and its `message.txt`.
3. It compares the exit code and the printed rule names with `expect.txt`.
4. It prints one row per fixture and the two counts, and exits with code zero only when every row passes.
5. `mutants.py` edits copies of `agents-lint` and `AGENTS.md` and requires `tests/test_proof.py` to go red.

## Test and mutation evidence

Measured on 2026-10-25 on macOS by running both oracles from the repo root. Each exited with code zero (rc=0). Last line of `python3 evaluate.py`:

```text
good changes passed: 2/2
```

Last line of `python3 mutants.py`:

```text
mutants killed 18/18
```

Both last lines side by side, copied from the two blocks above:

```text
| oracle | last line |
|---|---|
| python3 evaluate.py | good changes passed: 2/2 |
| python3 mutants.py | mutants killed 18/18 |
```

## Change log

| Date | Change | Oracle after |
|---|---|---|
| 2026-10-25 | Additive restructuring to the README standard: sections added (`git show e090480 -- README.md` shows the diff) | `python3 evaluate.py` last line `good changes passed: 2/2`; `python3 mutants.py` last line `mutants killed 18/18` |
| 2026-10-10 | First commits: linter, rules file, synthetic fixtures, tests (date from the repo git log) | none: no oracle output was recorded for those commits |

## License

MIT, see [LICENSE](LICENSE).
