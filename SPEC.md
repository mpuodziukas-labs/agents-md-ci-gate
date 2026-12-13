# Spec

Goal: enforce the rules written in the fenced block of `AGENTS.md` against a unified diff and a commit message, so a change that breaks a written rule exits 1 instead of merging.

Inputs: `AGENTS.md` (fenced rules block), a unified diff, a commit message; the synthetic changes under `fixtures/`.

Outputs: one line per violation from `agents-lint` and its exit code (0 clean, 1 violations, 2 usage error or no rules); the evaluator rows with `bad changes caught: N/N` and `good changes passed: N/N`; `mutants killed N/N`.

Invariants: every bad fixture exits 1 and names its rule, every good fixture exits 0 with no output, zero rules fails closed with exit 2, the README output block equals the evaluator output.

Limits: rules are path and pattern checks, not code quality or intent; renames, binary files and submodules are not modelled. See the README Limitations section.

| step | command | what it proves |
|---|---|---|
| oracle | `python3 evaluate.py` | each bad fixture trips its rule and each good fixture passes |
| test suite | `make test` | the evaluator and the pytest suite pass on the working tree and in a fresh clone |
| mutation pass | `make mutants` | each flipped decision turns its tests red, exit 0 only when all are killed |
| results block | `make check` | the README output block equals what `report.py` prints from the code |
