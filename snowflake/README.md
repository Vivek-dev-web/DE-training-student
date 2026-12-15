# Snowflake change scripts

Versioned scripts for objects that dbt does not own (day 40). Each runs once, in version order,
recorded by [schemachange](https://github.com/Snowflake-Labs/schemachange) in `METADATA.SCHEMACHANGE.CHANGE_HISTORY`.

| Script | Day | Creates |
| --- | --- | --- |
| `V1.0.1__file_formats_and_stages.sql` | 9 | CSV/JSON/Parquet file formats, internal stage |
| `V1.0.2__raw_tables.sql` | 9 | Raw tables for every Cartwise dataset |
| `V1.1.0__cdc_stream_and_task.sql` | 11 | CDC stream, MERGE task, dynamic table |
| `V1.1.1__governance_policies.sql` | 12 | Masking and row access policies |
| `V1.2.0__snowpipe_adls.sql` | 32 | Storage and notification integrations, external stage, Snowpipe |

Run `setup/snowflake_bootstrap.sql` first. Then:

```bash
pip install schemachange
schemachange deploy -f snowflake -a $SF_ACCOUNT -u $SF_USER -r SYSADMIN -w WH_TRANSFORM \
  -d RAW -c METADATA.SCHEMACHANGE.CHANGE_HISTORY --create-change-history-table
```

Check `schemachange --help` for the flags of the version you install; they change between releases.
