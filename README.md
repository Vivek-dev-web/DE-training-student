# Modern Data Engineering Bootcamp — trainee repo

A 50-day, 10-week hands-on course built around one fictional company, **Cartwise Retail** (60 grocery stores in
10 Indian cities, an online shop and an app). You take the same data from raw files to governed, tested,
deployed data products on Snowflake, Azure Databricks, Azure Data Factory and Microsoft Fabric.

**Course material for enrolled trainees only. Do not share or redistribute.**

## How to use this repo

1. Do the one-time setup below (Python, Git, the dataset).
2. Before each week, set up that week's accounts and tools (see **Lab environment setup**).
3. Each day, open **[docs/README.md](docs/README.md)**: it links the day's slides (PDFs in `slides/`) and its lab guide
   (`labs/dayNN/README.md`) with the steps, the "done when" checklist and the checkpoint numbers to match.
4. Work in your own copy (see **Saving your work**), not in this repo.

## Weeks

| Week | Days | Topic | Code you will use |
| --- | --- | --- | --- |
| 1 | 1–5 | Python for data engineering | `python/cartwise_validator` |
| 2–3 | 6–15 | Snowflake and dbt | `setup/snowflake_bootstrap.sql`, `snowflake/`, `dbt_cartwise/` |
| 4 | 16–20 | PySpark | `python/cartwise_transforms` |
| 5 | 21–25 | Azure Databricks | `setup/azure_main.bicep`, `databricks/` |
| 6–7 | 26–35 | ADF, Azure Functions, advanced ADF | `adf/`, `functions/` |
| 8 | 36–40 | Git and Azure DevOps | `pipelines/`, `build/`, `adf-config/` |
| 9 | 41–45 | Comparative study and capstone | `benchmarks/`, `labs/day43`, `capstone/` |
| 10 | 46–50 | Microsoft Fabric | `fabric/`, `labs/day49/replay.py` |

Quizzes are in `quizzes/` (days 5, 10, 15, 20, 25, 30, 35, 40 and 50).

## Layout

```
data/            generate_data.py (seed 42) and the Azure SQL / control-table scripts
slides/weekNN/   one PDF per day (dayNN-<topic>.pdf)
notes/weekNN/    concept notes: one 10–15 minute reading per day
labs/dayNN/      one lab guide per day: objectives, steps, done-when, checkpoint numbers, code links
quizzes/         9 quizzes x 15 questions
capstone/        briefs and rubric
python/          cartwise_validator (week 1) and cartwise_transforms (week 4) packages, with tests
setup/           Snowflake bootstrap/teardown, Azure Bicep, upload and teardown scripts
snowflake/       versioned change scripts for schemachange
dbt_cartwise/    dbt project: staging, marts, snapshot, macros, seeds, tests
databricks/      bundle: Lakeflow pipeline, job, notebooks
adf/             Data Factory content + adf-config/ parameters + build/ for CI
functions/       Azure Functions (Python v2): validate, notify, vendor-drop router
pipelines/       Azure DevOps CI and multi-stage release
fabric/          Fabric notebook, warehouse SQL, KQL, Dataflow Gen2
benchmarks/      the day 41 benchmark kit
```

## One-time setup (day 1)

You need Python 3.11 or newer, Git and VS Code (or another editor). Once the virtual environment is active,
`python` and `pip` point at it on every platform, so every command after activation is the same everywhere.

### macOS and Linux (Terminal, zsh or bash)

```bash
git clone https://github.com/Vivek-dev-web/DE-training-student.git && cd DE-training-student
python3 -m venv .venv                                      # macOS has python3, not python, until the venv is active
source .venv/bin/activate
python -m pip install --upgrade pip
pip install numpy pandas pyarrow
python data/generate_data.py --out data/cartwise_data      # about 105 MB, identical for everyone
pip install -e "python/cartwise_validator[dev]"            # keep the quotes: zsh treats [dev] as a pattern
cartwise-validate data/cartwise_data/clickstream/events_2026-07-01.jsonl clickstream
```

No `python3` on your Mac? Install Homebrew from brew.sh, then `brew install python@3.12 git`.

### Windows (PowerShell)

```powershell
git clone https://github.com/Vivek-dev-web/DE-training-student.git; cd DE-training-student
py -3 -m venv .venv
.venv\Scripts\Activate.ps1                                  # Command Prompt: .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install numpy pandas pyarrow
python data/generate_data.py --out data/cartwise_data
pip install -e "python/cartwise_validator[dev]"
cartwise-validate data/cartwise_data/clickstream/events_2026-07-01.jsonl clickstream
```

If PowerShell refuses to run `Activate.ps1`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
The `.sh` scripts in `setup/` and `functions/` need Git Bash (installed with Git for Windows) or WSL2.

The last command should report 2 malformed lines and some duplicate events: that file is meant to fail.
`data/cartwise_data/` is ignored by Git; regenerate it any time with the same command.

## Lab environment setup

Set up each item before the week that needs it. Use free trials and your own subscription; never share keys.

| Needed from | Account or tool | How |
| --- | --- | --- |
| Week 1 | Python, Git, VS Code | One-time setup above |
| Week 2 (day 8) | Snowflake trial | Sign up at signup.snowflake.com (Enterprise edition, any Azure region near you) |
| Week 2 (day 14) | dbt Core | `pip install dbt-core dbt-snowflake` |
| Week 4 (day 16) | Java 17 for PySpark | See **Java for PySpark** below, then `pip install -e "python/cartwise_transforms[dev]"` |
| Week 5 (day 21) | Azure subscription | Free account or Pay-As-You-Go, with Owner rights on a resource group |
| Week 5 (day 21) | Azure CLI | macOS `brew install azure-cli`; Windows `winget install Microsoft.AzureCLI`; then `az login` |
| Week 5 (day 23) | Databricks CLI | macOS `brew tap databricks/tap && brew install databricks`; Windows `winget install Databricks.DatabricksCLI` |
| Week 6 (day 29) | Azure Functions Core Tools | macOS `brew tap azure/functions && brew install azure-functions-core-tools@4`; Windows `winget install Microsoft.Azure.FunctionsCoreTools` |
| Week 8 (day 36) | Azure DevOps organisation | dev.azure.com, sign in with the same account as Azure |
| Week 10 (day 46) | Microsoft Fabric trial | app.fabric.microsoft.com with a work or school account; start the trial from your account menu |

### Snowflake (day 8)

1. In Snowsight, open a worksheet as `ACCOUNTADMIN` and run `setup/snowflake_bootstrap.sql`. It creates the
   roles, warehouses, databases and a weekly credit cap (`rm_weekly`).
2. Set your connection for dbt and the scripts (put these in your shell profile, not in the repo):

   ```bash
   export SF_ACCOUNT=<orgname-accountname>   SF_USER=<you>   SF_PASSWORD=<password>
   ```
   ```powershell
   $env:SF_ACCOUNT="<orgname-accountname>"; $env:SF_USER="<you>"; $env:SF_PASSWORD="<password>"
   ```
3. `cp dbt_cartwise/profiles.example.yml ~/.dbt/profiles.yml` (Windows: copy it to `%USERPROFILE%\.dbt\`).
4. Days 9–12 run the change scripts in `snowflake/` in version order (see `snowflake/README.md`).

### Azure (day 21)

```bash
az login
az group create -n rg-cartwise-<you> -l centralindia
# edit setup/dev.bicepparam first: your initials and your Entra object ID
az deployment group create -g rg-cartwise-<you> -f setup/azure_main.bicep -p setup/dev.bicepparam
bash setup/upload_data.sh st<you>devcartwise                # copies data/cartwise_data to the landing container
```

This creates storage (landing, bronze, silver, gold), Key Vault, Databricks, Data Factory, Azure SQL and
Log Analytics, and grants their managed identities access. Then follow `databricks/README.md` (day 21–24),
`adf/README.md` (day 26) and `functions/README.md` (day 29).

### Java for PySpark (week 4)

```bash
# macOS (Homebrew), Intel and Apple silicon
brew install openjdk@17
echo 'export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"' >> ~/.zshrc
source ~/.zshrc && java -version

# Linux (Debian/Ubuntu)
sudo apt-get install -y openjdk-17-jre-headless
```

On Windows, install Eclipse Temurin 17 (choose "Set JAVA_HOME" in the installer). If local Spark gives
`winutils` errors, use WSL2 or run the week 4 labs in a Databricks notebook.

### Fabric (day 46)

Follow `fabric/README.md`: workspace, lakehouse, shortcuts to your ADLS silver data, then the notebook.

## Cost control and teardown

- Snowflake: warehouses auto-suspend after 60 seconds and `rm_weekly` caps credits. At the end of the course
  run `setup/snowflake_teardown.sql`.
- Azure: at the end of each cloud week, pause or delete what you don't need. At the end of the course run
  `bash setup/teardown_azure.sh rg-cartwise-<you>` (it asks you to type the name to confirm).
- Fabric: the trial ends by itself after 60 days; delete the workspace when you finish.

## Saving your work

You can read this repo but should not push to it. Keep your work in your own **private** repo:

```bash
git remote rename origin course
git remote add origin https://github.com/<your-user>/<your-repo>.git
git push -u origin main
git pull course main          # later: get the trainer's updates
```

In week 8 you will also push it to Azure Repos for the CI/CD labs. Never commit `profiles.yml`, `.env`,
`local.settings.json` or keys: `.gitignore` already excludes them.

## Checks

```bash
pip install ruff pytest -e "python/cartwise_validator[dev]" -e "python/cartwise_transforms[dev]"
ruff check . && ruff format --check .
pytest -q python/cartwise_validator python/cartwise_transforms functions/tests
```
