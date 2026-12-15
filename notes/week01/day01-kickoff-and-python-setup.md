# Day 1 concept notes: Kickoff and Python setup

*Week 1 · Python for data engineering* · Reading time about 12 minutes ·
[Slides](../../slides/week01/day01-kickoff-and-python-setup.pdf) · [Lab](../../labs/day01/README.md)

Today is about two things: understanding what you will build over the next ten weeks, and getting a Python
workspace that behaves the same way every time you open it. Neither is glamorous, but almost every problem
trainees hit in later weeks ("it works on my machine", "pip installed it but Python can't find it") goes back to
a shaky setup on day 1.

## 1. What a data engineer actually does

A data engineer builds and runs the systems that move data from where it is produced to where it is used, in a
form people can trust. In practice that means four kinds of work:

- **Ingestion**: getting data out of source systems (files, APIs, databases, event streams) reliably and repeatedly.
- **Transformation**: cleaning, joining and reshaping raw data into tables that answer business questions.
- **Orchestration**: running those steps in the right order, on a schedule or when new data arrives, and
  recovering when something fails.
- **Operations**: testing, deploying, monitoring and controlling cost, so the platform keeps working after you
  have moved on to the next project.

Analysts and data scientists consume what data engineers produce. If an analyst's dashboard shows yesterday's
sales twice, or a model trains on duplicate customers, the fault usually lies upstream in the pipeline. That is
why this course spends as much time on checking data and handling failure as on moving it.

## 2. The course route and the Cartwise case study

The course runs for 50 days over ten weeks. Each week adds one layer to the same platform:

| Week | Layer | What you build |
| --- | --- | --- |
| 1 | Python | A tested file validator |
| 2–3 | Snowflake and dbt | Raw tables, a star schema and tested dbt marts |
| 4 | PySpark | A tested transformation library |
| 5 | Azure Databricks | A Delta lakehouse with declarative pipelines |
| 6–7 | Azure Data Factory and Azure Functions | Metadata-driven ingestion and one master pipeline |
| 8 | Git and Azure DevOps | CI/CD from dev to prod |
| 9 | Comparison and capstone | Benchmarks and a deployed capstone |
| 10 | Microsoft Fabric | The same platform rebuilt on Fabric |

Every week uses the same fictional company, **Cartwise Retail**: 60 grocery and household stores in 10 Indian
cities, selling through stores, a website and an app. You get about 100,000 orders over 90 days, 200,000 web
and app events, and nine other datasets in CSV, JSON, JSON lines and Parquet.

Using one company for every tool is deliberate. When you load the same orders into Snowflake in week 2 and into
Databricks in week 5, any difference you notice comes from the platform, not from the data. By week 9 you can
compare platforms using your own measurements.

The data is synthetic and generated from a fixed random seed (42), so everyone's files are identical and every
checkpoint number in the labs is the same for the whole class. It also contains **planted problems**: duplicate
emails, missing cities, negative prices, late-arriving orders, broken JSON lines and more. Finding and handling
them is part of the course, just as it is part of the job.

## 3. The four tools on every laptop

**An editor (VS Code).** Any editor works, but VS Code with the Python and Pylance extensions gives you
autocomplete, inline errors and an integrated terminal. Select your project's interpreter with
*Python: Select Interpreter* so the editor uses the same Python as your terminal.

**Python 3.11 or newer.** Check with `python3 --version` on macOS and Linux or `py --version` on Windows. Newer
versions are faster and give clearer error messages. On Windows, the Microsoft Store sometimes installs a
`python` alias that opens the Store instead of running Python; turn it off under *Settings → Apps → App execution
aliases* and use the python.org installer.

**Git.** Git records every change you make as a commit, so you can see what changed, go back, and share work.
Check with `git --version`, then set your identity once:

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

**A virtual environment.** This is the one that trips people up, so it gets its own section.

## 4. Virtual environments: why and how

When you `pip install pandas`, the package is copied into a folder that belongs to one Python installation. If
every project installs into the same system Python, projects start to fight: one needs pandas 1.5, another needs
pandas 2.2, and upgrading for one breaks the other. Worse, on macOS and many Linux distributions the system
Python is used by the operating system itself.

A **virtual environment** is a private copy of the Python interpreter's package folder for one project. You
create it once, activate it whenever you work on the project, and everything you install goes into it.

```bash
python3 -m venv .venv            # create (Windows: py -3 -m venv .venv)
source .venv/bin/activate        # activate (Windows PowerShell: .venv\Scripts\Activate.ps1)
python -m pip install --upgrade pip
pip install numpy pandas pyarrow
python -m pip list               # what is installed in this environment
```

Three habits make virtual environments painless:

1. **One environment per project**, kept inside the project as `.venv/`.
2. **Never commit the environment.** It is large and machine-specific. Add `.venv/` to `.gitignore` and commit
   the *list* of packages instead (`requirements.txt` or `pyproject.toml`, which you meet on day 5).
3. **Check which Python you are running** when something looks wrong: `which python` (Windows: `where python`)
   should point inside `.venv`. If it does not, the environment is not active.

On macOS, `python` usually does not exist until the environment is active; outside it, use `python3`. Inside it,
`python` and `pip` both point at the environment on every platform. Faster tools such as `uv` do the same job;
we use the built-in `venv` so everyone's setup is identical.

## 5. Python building blocks for data work

You will write a lot of Python in this course, but mostly with a small set of features used well.

### Types that map to data

| Python type | Data meaning | Cartwise example |
| --- | --- | --- |
| `str` | text, including IDs | `"S001"`, `"C0000042"` |
| `int`, `float` | counts and amounts | `3` units, `49.5` rupees |
| `bool` | flags | `is_active = True` |
| `list` | an ordered collection of rows or values | the rows of a CSV |
| `dict` | one record with named fields; a parsed JSON object | `{"store_id": "S001", "city": "Pune"}` |
| `set` | distinct values; fast membership checks | every city that appears in `customers.csv` |
| `tuple` | a fixed group of values | `(18.52, 73.85)` latitude and longitude |

Two points matter for data work. First, **identifiers are text**, even when they look like numbers: a phone
number or a postcode stored as an integer loses its leading zero. Second, **a set answers "have I seen this
before?" in constant time**, which makes it the natural tool for finding duplicates or checking that every order
points to a known customer.

### Control flow and functions

A function turns a rule into something you can name, reuse and test. Type hints say what goes in and what comes
out; Python does not enforce them at run time, but your editor and tools such as ruff use them to catch mistakes.

```python
def order_band(total: float) -> str:
    """Classify an order total into a reporting band."""
    if total >= 2000:
        return "large"
    elif total >= 500:
        return "medium"
    return "small"
```

Keep functions small and free of side effects where you can: take inputs, return outputs, do not print or write
files inside them. Functions like that are easy to test on day 5 and easy to move into PySpark in week 4.

### Comprehensions

A comprehension builds a list, dict or set from another collection in one expression:

```python
bands = [order_band(t) for t in totals]                    # list
large = [t for t in totals if t >= 2000]                   # list with a filter
city_by_store = {s["store_id"]: s["city"] for s in stores} # dict: a lookup table
unique_cities = {s["city"] for s in stores}                # set: distinct values
```

Use them when the logic fits on one line. When it needs several steps or error handling, a normal `for` loop is
clearer. You will read comprehensions constantly in later weeks, including inside Spark and Airflow code.

## 6. Reading a file with the standard library

Before reaching for pandas, it is worth knowing what Python can do on its own. The `csv` module reads a file
row by row, and `csv.DictReader` turns each row into a dict keyed by the header:

```python
import csv
from collections import Counter

with open("data/cartwise_data/stores.csv", newline="") as fh:
    rows = list(csv.DictReader(fh))

print(len(rows), "stores")                                    # 60 stores
print(Counter(r["city"] for r in rows).most_common(3))        # 6 stores in each city
```

Three details are worth noticing:

- **`with open(...)`** closes the file even if your code fails halfway through.
- **`newline=""`** is what the `csv` documentation asks for; without it, line endings inside quoted fields can
  be misread on Windows.
- **Every value is a string.** `"49.50"` is not a number until you convert it. Typed loading is one reason we
  move to pandas on day 3, and later to schemas in Spark and Snowflake.

`Counter` from `collections` is a dict that counts things. `Counter(values).most_common(n)` is the fastest way
to answer "what are the top n values?" for a column.

## 7. Paths and where your script runs

The most common day 1 error is `FileNotFoundError` for a file that plainly exists. The cause is almost always
the **current working directory**: a relative path such as `data/cartwise_data/stores.csv` is resolved from the
folder you ran the command in, not from the folder the script lives in. Run scripts from the repository root, or
build paths from the script's own location:

```python
from pathlib import Path
ROOT = Path(__file__).resolve().parent
stores = ROOT / "data" / "cartwise_data" / "stores.csv"
```

You will use `pathlib` properly on day 2.

## Common mistakes

- Installing packages before activating the environment, so they land in the system Python.
- Committing `.venv/` or the generated `cartwise_data/` folder. Both are ignored by the course `.gitignore` for
  a reason.
- Treating IDs or phone numbers as integers.
- Changing the generator's seed or scale and then wondering why checkpoint numbers differ.
- Running a script from the wrong folder and blaming the path.

## Check your understanding

1. Why does the course use one company's data for every platform?
2. You run `pip install pandas` and then `import pandas` fails in VS Code. Name two likely causes.
3. Which Python type would you use to find every distinct city in `customers.csv`, and why?
4. Why should `customer_id` be read as text even if it looked numeric?
5. What does `with open(...)` give you that a bare `open(...)` does not?

<details><summary>Answers</summary>

1. Differences you measure then come from the tool, not the data, so comparisons are fair; and every checkpoint
   number is the same for everyone.
2. The environment was not active when you installed, or VS Code is using a different interpreter from your
   terminal.
3. A `set`: it keeps each value once and checks membership quickly.
4. Numeric conversion drops leading zeros and invites arithmetic on values that are labels.
5. The file is closed automatically, even when an error happens inside the block.

</details>

## Interview questions

- What is the difference between a data engineer and a data analyst on a typical team?
- Why would you use a virtual environment, and what do you commit instead of it?
- How would you count the most common values in a column using only the standard library?

## Go deeper

- Python documentation: [venv](https://docs.python.org/3/library/venv.html),
  [csv](https://docs.python.org/3/library/csv.html),
  [collections.Counter](https://docs.python.org/3/library/collections.html#collections.Counter)
- [Python Packaging User Guide: installing packages in a virtual environment](https://packaging.python.org/en/latest/guides/installing-using-pip-and-virtual-environments/)
- [Pro Git book, chapters 1–2](https://git-scm.com/book/en/v2) (free)
- [Data Engineering Wiki](https://github.com/data-engineering-community/data-engineering-wiki), a
  community glossary of data engineering terms (CC0)
- [Python essentials for data engineers](https://github.com/josephmachado/python_essentials_for_data_engineers)
  by Joseph Machado, worked examples of Python patterns used in pipelines
