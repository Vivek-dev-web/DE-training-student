# Day 33: Security and networking

*Week 7 · ADF advanced features and integration · Day 33* · [Slides (PDF)](../../slides/week07/day33-security-and-networking.pdf) · [Concept notes](../../notes/week07/day33-security-and-networking.md)

Take the platform off the public internet: managed virtual network, private endpoints and a self-hosted runtime for on-premises data.

## Objectives

- Explain public, service and private endpoints
- Enable a managed virtual network for ADF
- Approve managed private endpoints
- Install a self-hosted integration runtime
- Know where Purview fits

## Lab: Private data path and an on-premises copy

Time: about 2 hours.

1. Enable a managed VNet integration runtime
2. Create and approve private endpoints for ADLS, Key Vault and Azure SQL
3. Switch linked services to the managed VNet runtime and test
4. Turn off public network access on storage and rerun a pipeline
5. Install a self-hosted IR on your laptop and copy a local CSV to landing/
6. Store the Snowflake key in Key Vault and reference it

### Done when

- [ ] Pipelines run with storage public access off
- [ ] Local file copied through the self-hosted IR
- [ ] No secrets in linked services

## Checkpoint: Checkpoint

| Test | Expected |
| --- | --- |
| Laptop lists storage with public access off | Refused |
| ADF copy through private endpoint | Succeeds |
| Self-hosted IR status | Running, 1 node |

Turn storage public access back on at the end if later labs need it from your laptop.

## Reference: today's demo (Private copy from ADLS)

```
# from your laptop, storage public access disabled:
az storage blob list --account-name st<you>cartwise -c landing --auth-mode login
# -> AuthorizationFailure: This request is not authorized ... (public access off)

# in ADF, same storage through the managed private endpoint:
Debug pl_copy_sql_to_parquet  -> Succeeded
```

## Code in this repo

- [`setup/azure_main.bicep`](../../setup/azure_main.bicep)
- [`adf/`](../../adf/)

Previous: [Day 32](../day32/README.md) · Next: [Day 34](../day34/README.md)
