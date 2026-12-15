# Day 4: APIs, databases and secrets

*Week 1 · Python for data engineering · Day 4* · [Slides (PDF)](../../slides/week01/day04-apis-databases-and-secrets.pdf) · [Concept notes](../../notes/week01/day04-apis-databases-and-secrets.md)

Pull data from a paged REST API, load it into a database, and do it again incrementally, with no secrets in your code.

## Objectives

- Call a REST API and follow its pages
- Make API calls resilient with timeouts and retries
- Write to a database safely with parameterised SQL
- Load only new rows using a watermark
- Keep connection details and keys out of code

## Lab: API client and incremental loader

Time: about 2 hours.

1. Serve suppliers/ locally and write load_suppliers.py with paging, retries and logging
2. Load the suppliers into SQLite with parameterised SQL
3. Create an etl_state table with a watermark for orders
4. Load orders for July only, then run again with August added: only August rows load
5. Move the database path and API base URL into .env
6. Commit everything except .env

### Done when

- [ ] 80 suppliers in the table
- [ ] Second run of the same data loads 0 rows
- [ ] No paths or URLs hard-coded

## Checkpoint: Expected results

| Run | Rows loaded |
| --- | --- |
| Suppliers (4 pages) | 80 |
| Orders run 1: July files | 29,960 |
| Orders run 2: July + August files | 36,241 |
| Orders run 3: same files again | 0 |

Counts by order month; your run 2 may differ slightly if you filter by file name instead of updated_at.

## Reference: today's demo (Supplier API to SQLite)

```
$ cd cartwise_data/suppliers && python -m http.server 8000 &
$ python load_suppliers.py
INFO loader page 1: 20 suppliers
INFO loader page 2: 20 suppliers
INFO loader page 3: 20 suppliers
INFO loader page 4: 20 suppliers
INFO loader loaded 80 suppliers into cartwise.db
```

## Code in this repo

- [`python/cartwise_validator/`](../../python/cartwise_validator/)

Previous: [Day 3](../day03/README.md) · Next: [Day 5](../day05/README.md)
