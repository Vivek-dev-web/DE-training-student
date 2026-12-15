# Day 4 concept notes: APIs, databases and secrets

*Week 1 · Python for data engineering* · Reading time about 13 minutes ·
[Slides](../../slides/week01/day04-apis-databases-and-secrets.pdf) · [Lab](../../labs/day04/README.md)

So far your data has come from files on your laptop. Real pipelines also pull from web APIs and write into
databases, and they run again and again: every night, every hour, every time a file lands. Today covers the
three skills that make repeated loads safe: calling APIs resiliently, writing to databases without injection
risks, and loading only what is new. You also learn to keep passwords and keys out of your code.

## 1. REST APIs in brief

Most web APIs you will call follow the REST style: you send an HTTP **request** to a URL and get back a
**response** with a status code and a body, usually JSON.

- **Methods.** `GET` reads data; `POST`, `PUT` and `DELETE` change it. Data ingestion is almost always `GET`.
- **Query parameters and headers.** Filters such as `?updated_since=2026-07-01` go in the URL; credentials such
  as an API key usually go in a header (`Authorization: Bearer …` or `x-api-key: …`).
- **Status codes.** `200` means OK. `4xx` means the request was wrong (`401` not authorised, `404` not found,
  `429` too many requests). `5xx` means the server failed. The distinction matters for retries: a `400` will
  fail every time, while a `503` may succeed in a few seconds.

## 2. Pagination: following the pages

APIs rarely return thousands of records in one response. They split results into **pages** and tell you how to
get the next one. The common styles are:

| Style | How you ask for the next page | Notes |
| --- | --- | --- |
| Next link | Follow the `next` URL in the response | Simplest; used by the Cartwise supplier API |
| Offset/limit | `?offset=100&limit=100` | Rows can shift between pages if data changes during the read |
| Cursor/token | Send back an opaque token from the last response | Stable under change; common in large APIs |

The Cartwise supplier "API" is four JSON pages of 20 suppliers, each with a `next_page` field that is `null` on
the last page. You serve it locally with `python -m http.server 8000` from the `suppliers/` folder.

```python
import requests

base = "http://localhost:8000/"
url = base + "page_1.json"
suppliers = []
while url:
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    body = r.json()
    suppliers.extend(body["data"])
    url = base + body["next_page"] if body["next_page"] else None
print(len(suppliers))   # 80
```

Two lines in there are not optional. **`timeout=10`**: without a timeout, a server that never answers makes your
job hang forever, and a hung job is worse than a failed one because nobody is alerted. **`raise_for_status()`**
turns an HTTP error into a Python exception, so a `500` page is never parsed as if it were data.

## 3. Retries with backoff

Networks and servers fail briefly all the time. A pipeline that gives up on the first `503` will page someone at
2 a.m. for nothing. A pipeline that retries immediately and endlessly can make an overloaded server worse.
The standard answer is **retry with exponential backoff**: try again after 1 second, then 2, then 4, then 8, and
give up after a fixed number of attempts.

```python
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

retry = Retry(total=5, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
session = requests.Session()
session.mount("http://", HTTPAdapter(max_retries=retry))
session.mount("https://", HTTPAdapter(max_retries=retry))

r = session.get(url, timeout=10)
```

- Retry only what might succeed later: `429` (slow down) and `5xx` (server trouble). Never retry `400` or `401`.
- A `Session` reuses the network connection across calls, which is faster for many pages.
- If the API sends a `Retry-After` header with a `429`, urllib3 respects it by default.
- Retries are only safe when the call is **idempotent**: doing it twice has the same effect as doing it once.
  `GET` is idempotent. A `POST` that creates an order is not.

You meet the same ideas in Data Factory (activity retry policies, day 31) and Azure Functions.

## 4. Writing to a database safely

Python talks to most databases through the same pattern: connect, execute SQL, commit. SQLite ships with
Python and is perfect for learning; the code for Azure SQL with `pyodbc` looks almost identical.

```python
import sqlite3

con = sqlite3.connect("cartwise.db")
con.execute("""
    CREATE TABLE IF NOT EXISTS supplier (
        supplier_id TEXT PRIMARY KEY, name TEXT, city TEXT, phone TEXT
    )""")
rows = [
    (s["supplier_id"], s["supplier_name"], s["address"]["city"], s["contact"]["phone"])
    for s in suppliers
]
con.executemany("INSERT OR REPLACE INTO supplier VALUES (?, ?, ?, ?)", rows)
con.commit()
```

**Always use placeholders** (`?` in SQLite, `?` or `%s` in other drivers) and pass values separately. Never
build SQL with f-strings or string concatenation. A supplier named `O'Brien` breaks an f-string query because
the apostrophe ends the string early; a malicious value can do far worse. That is **SQL injection**, and
placeholders prevent it completely because the database receives the values as data, never as SQL.

`executemany` sends many rows in one call, which is much faster than one `execute` per row. `INSERT OR REPLACE`
(an upsert) makes the load idempotent: running it twice leaves the same 80 suppliers, not 160.

## 5. Full loads and incremental loads

A **full load** copies everything every time. It is simple and always correct, and it is the right choice for
small reference tables such as stores and suppliers. It stops being practical when the table is large and only
a small part changes each day.

An **incremental load** copies only what changed since the last run. The most common way to know "what changed"
is a **watermark**: a column that only goes up, such as `updated_at` or an increasing ID.

1. **Read the watermark**: the highest `updated_at` loaded last time, kept in a small state table.
2. **Select newer rows**: only rows with `updated_at` greater than the watermark.
3. **Load the rows and move the watermark in one transaction**, so either both happen or neither does.

```python
wm = con.execute("SELECT last_wm FROM etl_state WHERE source = 'orders'").fetchone()[0]
new = orders[orders["updated_at"] > wm]

if not new.empty:
    with con:   # one transaction: commit both or roll back both
        new.to_sql("orders", con, if_exists="append", index=False)
        con.execute("UPDATE etl_state SET last_wm = ? WHERE source = 'orders'",
                    (new["updated_at"].max(),))
print(len(new), "new rows")
```

Why one transaction? If the rows load but the watermark update fails, the next run loads the same rows again
and you get duplicates. If the watermark moves but the rows fail, data is skipped forever. Doing both together
removes both failure modes. The `if not new.empty` guard matters too: the maximum of an empty column is missing,
and writing that into the state table breaks every later run.

The test of an incremental loader is simple: **run it twice on the same data; the second run loads 0 rows.**

Watermarks have one known weakness: a source row updated with an *older* timestamp, or written late with a
timestamp that has already passed the watermark, is missed. Cartwise's late-arriving orders show why the choice
of column matters. Filtering by file date and filtering by `updated_at` give slightly different answers, and
`updated_at` is the one that reflects when the row actually changed. Data Factory uses exactly this pattern on
day 31, and change data capture (week 3 and week 5) handles the cases watermarks cannot.

## 6. Keeping secrets out of code

A database password or API key in source code ends up in Git, and anything in Git history is effectively public
to everyone who can clone the repository, forever. Deleting the line in a later commit does not remove it from
history. A leaked secret must be **rotated** (replaced with a new one), not just deleted.

The rule: **configuration and secrets come from the environment, never from code.**

```bash
# .env  (on your laptop only; listed in .gitignore)
CARTWISE_DB_URL=sqlite:///cartwise.db
SUPPLIER_API_BASE=http://localhost:8000/
```

```python
import os
from dotenv import load_dotenv

load_dotenv()                                 # reads .env into the environment, if present
base = os.environ["SUPPLIER_API_BASE"]        # fails loudly if it is missing
```

- Use `os.environ["NAME"]` for required settings so a missing value fails immediately with a clear error.
- Commit a `.env.example` with the variable names and dummy values, so others know what to set.
- In Azure the same names come from Key Vault or app settings (days 26 and 29); in Azure DevOps from variable
  groups (week 8). Your code does not change, only where the values come from.

GitHub scans public repositories for known key formats and alerts the provider, but by then the key may already
have been copied. Prevention is much cheaper.

## Common mistakes

- No `timeout` on HTTP calls, so a dead server hangs the pipeline.
- Retrying `4xx` errors, or retrying with no delay and no limit.
- Building SQL with f-strings.
- Updating the watermark outside the load transaction.
- Not handling an empty batch, so the watermark becomes null.
- Committing `.env`, then "fixing" it by deleting the file in the next commit.

## Check your understanding

1. Which status codes are worth retrying, and why not the others?
2. Why does `INSERT OR REPLACE` make the supplier load safe to rerun?
3. What goes wrong if rows load but the watermark update fails?
4. How do you prove an incremental loader works?
5. You committed an API key yesterday and removed it today. Is it safe?

<details><summary>Answers</summary>

1. `429` and `5xx`: they describe temporary conditions. `4xx` errors such as `400` or `401` will fail the same way
   every time.
2. Rows with an existing key are replaced rather than added, so the end state is the same however many times it
   runs.
3. The next run starts from the old watermark and loads the same rows again, creating duplicates.
4. Run it twice on the same data; the second run must load 0 rows.
5. No. It is still in Git history. Rotate the key.

</details>

## Interview questions

- How do you make an API ingestion job resilient to failures and rate limits?
- Explain full versus incremental loads, and how a watermark works.
- How do you manage secrets for a pipeline across dev, test and production?

## Go deeper

- [Requests: advanced usage](https://requests.readthedocs.io/en/latest/user/advanced/) (sessions, timeouts,
  adapters)
- [urllib3 Retry reference](https://urllib3.readthedocs.io/en/stable/reference/urllib3.util.html)
- Python documentation: [sqlite3](https://docs.python.org/3/library/sqlite3.html), including the section on
  placeholders
- [OWASP: SQL injection prevention cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)
- [The Twelve-Factor App: config](https://12factor.net/config)
- [Python for data engineering](https://github.com/darshilparmar/python-for-data-engineering) by Darshil
  Parmar, notebooks covering APIs and databases from Python
