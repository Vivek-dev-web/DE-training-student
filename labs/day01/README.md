# Day 1: Kickoff and Python setup

*Week 1 · Python for data engineering · Day 1* · [Slides (PDF)](../../slides/week01/day01-kickoff-and-python-setup.pdf) · [Concept notes](../../notes/week01/day01-kickoff-and-python-setup.md)

Meet Cartwise Retail, set up your Python workspace and write your first data script.

## Objectives

- Explain the 10-week route and what you will build
- Set up VS Code, Python 3.11+, Git and a virtual environment
- Generate the Cartwise dataset pack on your laptop
- Use Python types, control flow, functions and comprehensions to read data files

## Lab: Explore the Cartwise files

Time: about 2 hours.

1. Fork the course repo and clone it to your laptop
2. Create and activate .venv, then install numpy, pandas and pyarrow
3. Run python data/generate_data.py and confirm 90 files in orders/
4. Write explore.py: for each CSV in cartwise_data/, print its name, row count and column count
5. Count the 2026-07-01 orders by channel with csv.DictReader and Counter
6. Commit explore.py and push

### Done when

- [ ] explore.py runs with no errors
- [ ] Row and column counts match the checkpoint
- [ ] Your commit is on your fork

## Checkpoint: Your output should match

```
stores.csv        rows=60      cols=9
products.csv      rows=1500    cols=10
customers.csv     rows=20000   cols=12

orders_2026-07-01.csv by channel
Store   487
App     200
Online  161
```

Different numbers? Check that you ran the generator with the default seed (42) and scale (1).

## Reference: today's demo (Read a CSV with the standard library)

```
import csv
from collections import Counter

with open("cartwise_data/stores.csv", newline="") as fh:
    rows = list(csv.DictReader(fh))

print(len(rows), "stores")
print(Counter(r["city"] for r in rows).most_common(3))
```

## Code in this repo

- [`data/generate_data.py`](../../data/generate_data.py)
- [`data/README.md`](../../data/README.md)

Next: [Day 2](../day02/README.md)
