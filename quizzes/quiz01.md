# Quiz 1: Week 1: Python for data engineering

Day 5 · 20 minutes · 15 questions · one answer each.

**1. Which command creates an isolated environment for the course project?**

- A. pip freeze > venv
- B. pip install --user
- C. conda update python
- D. python -m venv .venv

**2. events_2026-07-01.jsonl has 2 malformed lines. What should the validator do?**

- A. Stop at the first bad line
- B. Skip them silently
- C. Delete the file
- D. Record their line numbers and carry on

**3. Which logging call records a stack trace from inside an except block?**

- A. logging.info()
- B. logger.debug(stack=True)
- C. logger.exception()
- D. print(e)

**4. Why read a 2 GB CSV with pandas chunksize?**

- A. To keep memory bounded
- B. To make it multi-threaded
- C. To sort it faster
- D. To infer better types

**5. Where should the Azure SQL password for the day 4 loader live?**

- A. In an environment variable or Key Vault
- B. In the script
- C. In the README
- D. In a committed config.yaml

**6. What does an incremental API loader store between runs?**

- A. The API key
- B. Nothing
- C. The full response
- D. A watermark such as the last updated_at

**7. Which pandas call finds duplicate event_id values?**

- A. df[df.event_id.duplicated()]
- B. df.event_id.unique()
- C. df.drop_duplicates()
- D. df.event_id.nunique()

**8. What is a dataclass mainly for in the validator?**

- A. Holding a typed result object with little boilerplate
- B. Speeding up loops
- C. Parallelism
- D. Logging

**9. Which file declares the package's console script cartwise-validate?**

- A. requirements.txt
- B. pyproject.toml
- C. setup.cfg only
- D. __init__.py

**10. A test needs a small sample CSV. Where is the best place to create it?**

- A. In the real data folder
- B. In /tmp by hand
- C. In a pytest tmp_path fixture
- D. On the desktop

**11. What does ruff do in this course?**

- A. Lints and formats code
- B. Builds wheels
- C. Runs tests
- D. Deploys to Azure

**12. Which status should a file with warnings but no errors get?**

- A. PASS (with warnings listed)
- B. SKIP
- C. FAIL
- D. ERROR

**13. Which read is right for a newline-delimited JSON file?**

- A. One json.loads per line
- B. yaml.safe_load
- C. pd.read_csv
- D. json.load(f)

**14. Why pin a random seed in generate_data.py?**

- A. Smaller files
- B. Security
- C. So everyone gets identical data and checkpoints
- D. Speed

**15. What should git never contain in this course?**

- A. SQL scripts
- B. README files
- C. Tests
- D. profiles.yml, .env and keys
