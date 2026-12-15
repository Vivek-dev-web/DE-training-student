# Day 21: Azure and Databricks setup

*Week 5 · Azure Databricks · Day 21* · [Slides (PDF)](../../slides/week05/day21-azure-and-databricks-setup.pdf) · [Concept notes](../../notes/week05/day21-azure-and-databricks-setup.md)

Stand up the Cartwise lakehouse on Azure: storage, Key Vault, a Databricks workspace and Unity Catalog, with no keys in any notebook.

## Objectives

- Create Azure resources with infrastructure as code
- Explain the Databricks control and compute planes
- Set up Unity Catalog storage credentials and external locations
- Pick the right compute type
- Install the week 4 wheel on a cluster

## Lab: Workspace reading ADLS through Unity Catalog

Time: about 2 hours.

1. Activate the Azure free account and set a budget alert at $50 and $100
2. Deploy the Bicep template and upload the dataset to landing/
3. Create the storage credential, external location and cartwise catalog
4. Create bronze, silver and gold schemas and a landing volume
5. Install the cartwise_transforms wheel on a single-node cluster
6. List landing/ files from a notebook with no keys in the code

### Done when

- [ ] Budget alerts set
- [ ] Catalog and three schemas exist
- [ ] Notebook lists files through Unity Catalog

## Checkpoint: Expected notebook output

```
display(dbutils.fs.ls("abfss://landing@st<you>cartwise.dfs.core.windows.net/"))
# clickstream/  customers.csv  customers_cdc/  inventory/  order_items/
# orders/  payments.jsonl  products.csv  stores.csv  suppliers/

import cartwise_transforms
cartwise_transforms.__version__     # '0.1.0'
```

## Reference: today's demo (Deploy the Bicep template)

```
az login
az group create -n rg-cartwise-<you> -l centralindia
az deployment group create -g rg-cartwise-<you> \
   --template-file setup/azure_main.bicep \
   --parameters prefix=<you>

az storage fs directory upload -f landing --account-name st<you>cartwise \
   -s cartwise_data/* --recursive --auth-mode login
```

## Code in this repo

- [`setup/azure_main.bicep`](../../setup/azure_main.bicep)
- [`databricks/notebooks/01_setup_unity_catalog.sql`](../../databricks/notebooks/01_setup_unity_catalog.sql)

Previous: [Day 20](../day20/README.md) · Next: [Day 22](../day22/README.md)
