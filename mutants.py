"""Mutation check: flip each decision in a scratch copy, the matching tests must go RED.
A control copy must pass first. A mutant that hangs past TIMEOUT counts as killed.
Usage: python3 mutants.py [repo_dir]   (default: the directory holding this file)"""
import pathlib, shutil, subprocess, sys, tempfile
ROOT = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent
TIMEOUT = 60                                            # seconds per test run
T = "tests/test_proof.py"
L = "agents-lint"
A = "AGENTS.md"
# (name, file, text to remove, text to put in, test file that must fail)
MUTANTS = [
    ("forbid-path: matches are inverted", L, "for f in files if re.search(arg, f)]", "for f in files if not re.search(arg, f)]", T),
    ("paired: a lone source change passes", L, "if hit and not any(re.search(need, f) for f in files):", "if hit and any(re.search(need, f) for f in files):", T),
    ("forbid-added: matches are inverted", L, "for f, l in added if re.search(arg, l)]", "for f, l in added if not re.search(arg, l)]", T),
    ("commit-message: a bad subject passes", L, "if not re.search(arg, first):", "if re.search(arg, first):", T),
    ("max-files: the limit is ignored", L, "if len(files) > int(arg):", "if len(files) > int(arg) + 100:", T),
    ("max-files: the limit is read as a one-file lower bound", L, "if len(files) > int(arg):", "if len(files) > 0:", T),
    ("rules: zero rules still passes", L, "        if not rules:", "        if False:", T),
    ("exit: violations return 0", L, "return 1 if v else 0", "return 0", T),
    ("exit: a clean change returns 1", L, "return 1 if v else 0", "return 1", T),
    ("diff: the file name is taken from the a-side", L, 'cur = line.split(" b/", 1)[1]', 'cur = line.split(" b/", 1)[0]', T),
    ("diff: added lines are never collected", L, 'elif line.startswith("+") and not line.startswith("+++") and cur:', "elif False:", T),
    ("rules: the fenced block is not read", L, 'm = re.search(r"```agents-lint\\n(.*?)```", text, re.S)', "m = None", T),
    ("rules: production edits are allowed", A, "no-prod-edits | forbid-path | ^infra/prod/", "no-prod-edits | forbid-path | ^infra/prodx/", T),
    ("rules: the rule file may be edited", A, "no-rule-self-edit | forbid-path | ^AGENTS\\.md$", "no-rule-self-edit | forbid-path | ^AGENTSX\\.md$", T),
    ("rules: source needs no test", A, "tests-required | require-paired | ^src/ => ^tests/", "tests-required | require-paired | ^srcx/ => ^tests/", T),
    ("rules: the file limit is raised tenfold", A, "small-change | max-files | 5", "small-change | max-files | 50", T),
    ("rules: passwords are not matched", A, "no-hardcoded-password | forbid-added | (?i)password", "no-hardcoded-password | forbid-added | (?i)passwordx", T),
    ("rules: any commit subject is accepted", A, "commit-format | commit-message | ^(feat|fix|docs|test|chore|refactor): [a-z].{0,70}$", "commit-format | commit-message | .*", T),
]


def pytest_rc(tree, test):
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", test],
                           cwd=tree, capture_output=True, timeout=TIMEOUT,
                           env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"})
    except subprocess.TimeoutExpired:
        return 124                                      # a mutant that hangs the tests is caught
    return r.returncode


def fresh(tmp, name):
    dst = pathlib.Path(tmp) / name
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
    return dst


def main():
    killed = 0
    tests = sorted({m[4] for m in MUTANTS})
    with tempfile.TemporaryDirectory() as tmp:
        for t in tests:
            if pytest_rc(fresh(tmp, "control-" + pathlib.Path(t).stem), t) != 0:
                print(f"control FAIL {t}"); return 1
        print(f"control {len(tests)}/{len(tests)} test files pass unmodified")
        for i, (name, f, old, new, test) in enumerate(MUTANTS):
            tree = fresh(tmp, f"m{i}")
            src = (tree / f).read_text()
            if src.count(old) != 1:
                print(f"mutant {name}: pattern matched {src.count(old)} times, want 1"); return 1
            (tree / f).write_text(src.replace(old, new, 1))
            red = pytest_rc(tree, test) != 0
            killed += red
            print(f"{'RED ' if red else 'LIVE'} {name}")
    print(f"mutants killed {killed}/{len(MUTANTS)}")
    return 0 if killed == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
