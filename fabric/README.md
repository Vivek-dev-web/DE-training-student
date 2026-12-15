# Microsoft Fabric (week 10, days 46–50)

Fabric reuses what you built on Azure: the silver files in ADLS (through shortcuts), the `cartwise_transforms`
wheel (through an environment) and the Azure SQL source (through mirroring). Nothing is copied by hand.

| Day | Item | File |
| --- | --- | --- |
| 46 | Workspace `ws-cartwise-dev`, lakehouse `lh_cartwise`, shortcuts to ADLS silver | `shortcuts.md` |
| 47 | Environment `env_cartwise` (your wheel), notebook `nb_build_gold` | `notebooks/nb_build_gold.py` |
| 48 | Mirrored `dbo.orders`, copy job, pipelines, Dataflow Gen2 for suppliers | `dataflows/suppliers_clean.pq` |
| 49 | Warehouse `wh_cartwise`, eventhouse `eh_cartwise`, Direct Lake model | `warehouse/*.sql`, `kql/*.kql`, `../labs/day49/replay.py` |
| 50 | Roles, OneLake security, Git integration, deployment pipeline `dp_cartwise` | `../labs/day50/README.md` |

## Capacity

Use the Fabric trial: it gives an F64-equivalent capacity for 60 days and needs a work or school account.
Pause or delete the workspace items when the course ends. If your tenant blocks trials, an F2 pay-as-you-go
capacity is enough for every lab except the Real-Time Dashboard refresh rate; pause it when you are not working.

## Git integration (day 50)

Connect `ws-cartwise-dev` to this repo with folder `/fabric/workspace`. Fabric writes each item as a folder
(`nb_build_gold.Notebook/`, `lh_cartwise.Lakehouse/` …). The files in `notebooks/`, `warehouse/` and `kql/` are the
readable sources you paste in on days 47–49; after day 50 the workspace folder is the source of truth.

## Expected results

| Check | Value |
| --- | --- |
| Shortcut rows: orders / order_items / customers / stores | 100,000 / 249,850 / 20,738 / 60 |
| `fct_sales` rows (Completed) | 232,544 |
| `fct_sales` revenue | 51,314,271.81 INR |
| Distinct orders in `fct_sales` | 93,053 |
| Copy job: stores / products · Dataflow: suppliers | 60 / 1,500 · 80 |
| Busiest day | 2026-08-15 |
