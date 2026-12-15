# Day 5 concept notes: Code quality and packaging

*Week 1 · Python for data engineering* · Reading time about 12 minutes ·
[Slides](../../slides/week01/day05-code-quality-and-packaging.pdf) · [Lab](../../labs/day05/README.md)

A script that works on your laptop today is not yet something a team can depend on. Today you turn the
validator into a **package**: installable with one command, run through a proper command-line interface,
covered by tests and kept tidy by a linter. These are the same habits that let Azure DevOps test and deploy your
code automatically in week 8, and that let your PySpark library run unchanged on Databricks and Fabric.

## 1. What "production quality" means for data code

Data code fails in quiet ways. A transformation that drops 2% of rows still runs green; a renamed column turns
a metric into nulls without an error. Quality practices exist to make those failures loud and early:

- **Structure** so each piece has one job and can be tested on its own.
- **Types and named results** so data moving between functions has a known shape.
- **Tests** that pin down what "correct" means, especially for broken inputs.
- **Consistent style** so reviews focus on logic, not formatting.
- **Version control** so every change is recorded, reviewable and reversible.

## 2. Dataclasses for results

Yesterday's validator returned a dict. Dicts are flexible, which is the problem: a typo such as
`result["eror"]` creates a new key instead of failing. A **dataclass** gives a result named, typed fields with
almost no code:

```python
from dataclasses import asdict, dataclass, field

@dataclass
class CheckResult:
    file: str
    dataset: str
    rows: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def status(self) -> str:
        return "FAIL" if self.errors else "PASS"

    def to_dict(self) -> dict:
        return {**asdict(self), "status": self.status}
```

- The decorator writes `__init__`, a readable `__repr__` and equality for you.
- `status` is a **property** computed from the errors, so it can never disagree with them.
- `field(default_factory=list)` gives every instance its own empty list. A plain `errors: list = []` default is
  rejected by dataclasses precisely because that one list would be shared between all instances.
- `asdict` turns the result back into plain data for JSON output.

Separating **errors** (block the load) from **warnings** (report, but allow) matters in practice. Late-arriving
orders are worth knowing about but should not stop a load; a missing column should.

## 3. Type hints

Type hints such as `def validate(path: Path, dataset: str) -> CheckResult:` document what a function expects
and returns. Python does not check them at run time, but your editor uses them for autocomplete and warnings,
and tools such as mypy or pyright can check a whole codebase. Use the modern built-in forms: `list[str]`,
`dict[str, int]` and `str | None`.

Hints pay off most at boundaries: the public functions other modules call, and anything that returns data.

## 4. A package layout

A package is a folder of Python modules plus a description of how to install it. The course uses the
**src layout**:

```
python/cartwise_validator/
  pyproject.toml
  README.md
  src/cartwise_validator/
    __init__.py
    checks.py        # check_csv, check_json_lines, check_parquet, validate
    cli.py           # argument parsing and exit codes only
    rules.json       # expected columns per dataset
  tests/
    conftest.py      # shared fixtures
    test_checks.py
    test_cli.py
```

Putting the code under `src/` means Python cannot import it by accident from the current folder. Tests can only
import it once it is installed, so they exercise what users will actually get, including data files such as
`rules.json`. Bugs like "works in the repo, missing file after install" show up in your tests instead of in
production.

## 5. pyproject.toml

`pyproject.toml` is the standard file that describes a Python project: its name, version, dependencies, the
commands it provides and the settings of tools such as pytest and ruff.

```toml
[project]
name = "cartwise-validator"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["pyarrow>=15"]

[project.optional-dependencies]
dev = ["pytest>=8", "ruff>=0.5"]

[project.scripts]
cartwise-validate = "cartwise_validator.cli:main"

[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[tool.setuptools.package-data]
cartwise_validator = ["rules.json"]
```

- **`dependencies`** are installed with the package. Use lower bounds (`>=15`) for libraries; pin exact versions
  only in applications you deploy.
- **`optional-dependencies`** groups extras: `pip install -e ".[dev]"` adds the test tools.
- **`[project.scripts]`** creates the `cartwise-validate` command, which calls `main()` in `cli.py`.
- **`package-data`** ships non-Python files. Forget it and the installed package cannot find `rules.json`.
- **`pip install -e .`** installs in *editable* mode: the command works, and edits to your source take effect
  immediately without reinstalling.

## 6. A command-line interface

Keep the CLI thin. It parses arguments, calls the real logic and turns the result into output and an exit code.
All decisions live in `checks.py`, where they can be tested without a command line.

```python
import argparse
import json
import sys

from cartwise_validator.checks import validate

def main() -> None:
    p = argparse.ArgumentParser(prog="cartwise-validate", description="Check a Cartwise data file.")
    p.add_argument("path", help="file, or a folder to check every file in it")
    p.add_argument("dataset", help="dataset name from rules.json, such as orders or clickstream")
    p.add_argument("--fail-on-warnings", action="store_true")
    args = p.parse_args()

    result = validate(args.path, args.dataset)
    print(json.dumps(result.to_dict(), indent=2))
    sys.exit(0 if result.status == "PASS" else 1)
```

`argparse` gives you `--help`, argument checking and error messages for free. The exit code is the contract
with whatever runs the command: a shell script, Data Factory or an Azure DevOps pipeline.

## 7. Testing with pytest

A unit test calls a function with known input and asserts on the output. pytest finds files and functions whose
names start with `test_` and runs them.

```python
from cartwise_validator.checks import check_json_lines

def test_counts_malformed_lines(tmp_path):
    f = tmp_path / "events.jsonl"
    f.write_text('{"event_id": "e1"}\n{"event_id": \n')
    result = check_json_lines(f)
    assert result.rows == 1
    assert len(result.errors) == 1
```

- **`tmp_path`** is a built-in **fixture**: pytest creates a fresh temporary folder for each test and passes it
  in. Tests never touch your real data, and never interfere with each other.
- **Your own fixtures** go in `conftest.py` and are shared by every test file, for example a fixture that writes a
  small valid orders CSV.
- **Test the broken cases.** The happy path is the least interesting test. The value is in pinning down what
  happens with a missing column, an empty file, a truncated JSON line or a Parquet file with the wrong schema.
- **One behaviour per test**, with a name that says what it checks. When `test_missing_column_is_an_error`
  fails, you know where to look without reading the code.
- **Watch a test fail.** Break the function on purpose once and confirm the test catches it; a test that never
  fails proves nothing.

Ten focused tests that run in under a second are worth more than one large test that needs real data. Run them
with `pytest -q`.

## 8. Consistent style with ruff

**ruff** is a fast linter and formatter for Python. `ruff format .` rewrites code into one consistent style, so
nobody argues about spacing in reviews. `ruff check .` finds real problems: unused imports, undefined names,
mutable default arguments, imports in the wrong order. Many issues it can fix itself with `ruff check --fix`.
The course repo configures the rules once in `ruff.toml`, and the same checks run in CI on every pull request
from day 37.

## 9. Git: the five commands for now

| Command | What it does |
| --- | --- |
| `git clone <url>` | Copy a repository to your laptop |
| `git status` | Show what changed and what is staged |
| `git add <files>` | Stage changes for the next commit |
| `git commit -m "message"` | Record a snapshot with a message |
| `git push` | Send your commits to the remote repository |

Commit small, related changes with messages that say *why*: "Report malformed JSON line numbers" is useful in six
months; "fix" is not. Run `git status` before every commit to make sure `.env`, `.venv/` and data files are not
included. Branches, pull requests and merge conflicts come in week 8.

## Common mistakes

- Logic inside `cli.py`, so it can only be tested by running the command.
- Forgetting `package-data`, so `rules.json` is missing after install.
- A shared mutable default such as `errors: list = []`.
- Tests that read the real `cartwise_data` folder, so they fail on a fresh clone.
- Only testing the happy path.
- Committing generated files or secrets because `git status` was not checked.

## Check your understanding

1. Why is `status` a property rather than a field in `CheckResult`?
2. What problem does the src layout prevent?
3. What does `pip install -e ".[dev]"` install, and what does `-e` change?
4. Why does `tmp_path` make tests more reliable?
5. What is the difference between `ruff format` and `ruff check`?

<details><summary>Answers</summary>

1. It is computed from `errors`, so it can never disagree with them.
2. Importing the code from the working folder by accident, which hides packaging mistakes such as missing data
   files.
3. The package, its dependencies and the `dev` extras (pytest, ruff). `-e` links to your source so edits apply
   without reinstalling.
4. Each test gets its own empty folder, so tests do not depend on real data or on each other.
5. `format` rewrites layout and style; `check` reports (and can fix) likely bugs and bad practices.

</details>

## Interview questions

- How do you structure a Python data project so it can be tested and deployed?
- What makes a good unit test for a data transformation?
- How would you package code so it runs both on a laptop and on a cluster?

## Go deeper

- [Python Packaging User Guide: packaging Python projects](https://packaging.python.org/en/latest/tutorials/packaging-projects/)
  and [writing pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)
- Python documentation: [dataclasses](https://docs.python.org/3/library/dataclasses.html),
  [argparse tutorial](https://docs.python.org/3/howto/argparse.html)
- [pytest: how to use fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html)
- [Ruff documentation](https://docs.astral.sh/ruff/)
- [Pro Git book, chapter 2: Git basics](https://git-scm.com/book/en/v2/Git-Basics-Getting-a-Git-Repository)
- [Python data engineer roadmap](https://github.com/python-data-engineering/python-data-engineer-roadmap), a
  curated path through Python skills for data engineers (Apache-2.0)
