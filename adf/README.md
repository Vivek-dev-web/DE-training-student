# Azure Data Factory

Git-integrated factory content (root folder `/adf`, collaboration branch `main`), as ADF Studio writes it.

| Item | Day | Purpose |
| --- | --- | --- |
| `linkedService/*` | 26 | ADLS, Azure SQL and Databricks via managed identity; Key Vault; REST; Azure Function (key in Key Vault) |
| `dataset/*` | 27 | Parameterised ADLS datasets (container, folder, file), SQL query, REST |
| `pipeline/pl_master`, `pl_load_one` | 28–29 | Metadata-driven ingestion from `dbo.etl_control`, function validation, audit rows, failure path |
| `pipeline/pl_orders_incremental` | 31 | Watermark load |
| `pipeline/pl_daily` | 32 | Master run: ingest → Databricks job → notify |
| `trigger/*` | 31 | Tumbling window and storage event triggers (both created stopped) |

Replace the `abc` prefix, `<sub>` and the Databricks job ID with yours, or connect ADF Studio to this folder and
fix them there. Deployment to test and prod uses `build/package.json` and `adf-config/*.parameters.json` (day 38).
