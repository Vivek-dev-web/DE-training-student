# Databricks

| Path | Day | What |
| --- | --- | --- |
| `notebooks/01_setup_unity_catalog.sql` | 21 | External location, catalog, schemas, volume |
| `notebooks/02_delta_merge_cdc.sql` | 22 | MERGE, Time Travel, RESTORE |
| `pipelines/*.sql` | 24 | Lakeflow declarative pipeline: bronze, silver (expectations, AUTO CDC), gold |
| `resources/medallion.yml`, `databricks.yml` | 24, 39 | Pipeline and daily job as a bundle with dev/test/prod targets |

```bash
pip install build
databricks bundle validate -t dev
databricks bundle deploy   -t dev
databricks bundle run      -t dev cartwise_daily
```

Edit the workspace URLs, service principal IDs and storage account names in `databricks.yml` first.
Bundle field names change between CLI versions: if `validate` complains, check the current bundle reference.
