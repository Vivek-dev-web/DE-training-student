# Day 21 concept notes: Azure and Databricks setup

*Week 5 · Azure Databricks* · Reading time about 13 minutes ·
[Slides](../../slides/week05/day21-azure-and-databricks-setup.pdf) · [Lab](../../labs/day21/README.md)

This week the Cartwise lakehouse moves to the cloud. Today is the foundation: the Azure resources the platform
needs, how Azure Databricks is put together, and Unity Catalog, which controls who can reach which data. As on
day 8 with Snowflake, the goal is to set things up the way a platform team would: as code, with no secrets in
notebooks and with cost alerts in place before anything runs.

## 1. Azure in five ideas

- **Tenant**: your organisation's Microsoft Entra ID (formerly Azure Active Directory) directory, which holds
  users, groups and identities.
- **Subscription**: the billing boundary. Everything you create is charged to a subscription.
- **Resource group**: a folder for related resources that share a lifecycle. The course gives each learner one
  group (`rg-cartwise-<you>`), so cleaning up is one command: delete the group.
- **Region**: where resources physically run (the course uses Central India). Keep related resources in one region
  to avoid latency and data transfer charges.
- **Role-based access control (RBAC)**: permissions are role assignments (such as *Storage Blob Data
  Contributor*) given to a user, group or **managed identity** at a scope (subscription, resource group or single
  resource).

A **managed identity** is an identity Azure creates for a resource, such as a Data Factory or a Databricks access
connector. The resource can authenticate to other Azure services as itself, and there is no password or key for
anyone to leak or rotate. Prefer managed identities over keys and secrets wherever a service supports them.

## 2. Infrastructure as code with Bicep

Clicking through the Azure portal is fine for learning and dangerous for anything you need to repeat: nobody can
review it, and the second environment never quite matches the first. **Bicep** is Azure's language for describing
resources declaratively. You state what should exist; Azure works out what to create or change.

`setup/azure_main.bicep` creates the whole Cartwise environment: an ADLS Gen2 storage account with `landing`,
`bronze`, `silver`, `gold` and `vendor-drops` containers, Key Vault, a Databricks access connector and workspace,
Data Factory, an Azure SQL database and Log Analytics, plus the role assignments that let them talk to each other.
Parameter files (`dev.bicepparam`, `test.bicepparam`) hold what differs per environment.

```bash
az login
az group create -n rg-cartwise-<you> -l centralindia
az deployment group create -g rg-cartwise-<you> -f setup/azure_main.bicep -p setup/dev.bicepparam
```

Deployments are **idempotent**: running the same template again changes nothing, and `az deployment group
what-if` shows what a change would do before you apply it. In week 8 the release pipeline deploys exactly this
template to test and production.

**ADLS Gen2** is Azure Blob Storage with the **hierarchical namespace** turned on, which gives real folders and
fast renames, important for Spark and Delta. Paths look like
`abfss://landing@<account>.dfs.core.windows.net/orders/`.

Before deploying anything in your own subscription, set **budget alerts** (Cost Management, for example at $50 and
$100). A forgotten cluster is the most common cloud training bill.

## 3. How Azure Databricks is built

Azure Databricks is split into two planes:

- **Control plane**, run by Databricks: the workspace web app, notebooks, the jobs scheduler, cluster management
  and Unity Catalog's metadata.
- **Compute plane**, where data is processed. With **classic compute**, clusters are virtual machines in your own
  Azure subscription; you pay Azure for the VMs and Databricks for **DBUs** (Databricks Units, a measure of
  processing time). With **serverless compute**, Databricks runs the machines in its own account, they start in
  seconds, and you pay DBUs only.

Your data stays in your storage account either way. Compute reads it, processes it and writes results back.

### Which compute when

| Compute | Use for |
| --- | --- |
| Serverless notebooks and jobs | Quick start and most jobs, with nothing to manage |
| Job compute | Scheduled production jobs on classic compute; a cluster created per run, lowest DBU rate |
| All-purpose compute | Interactive development shared by a team |
| SQL warehouse | SQL, dashboards and dbt |

All-purpose clusters are the costliest option and the easiest to forget. Set **auto-termination** (15 minutes in
the course) on every one. Production work should run on job compute or serverless, never on an interactive cluster.

## 4. Unity Catalog

**Unity Catalog** is Databricks' governance layer: one place to define data objects, permissions, lineage and
auditing, shared by all workspaces in a region.

```
metastore (one per region)
  └── catalog          cartwise
        ├── schema     bronze     tables, views, volumes, functions
        ├── schema     silver
        └── schema     gold
```

Every table has a **three-part name**: `cartwise.silver.orders`. That is the same idea as Snowflake's
`database.schema.table`, and it replaces the older single-workspace Hive metastore.

**Managed tables** let Unity Catalog decide where files live and manage their lifecycle, and they are the default
and recommended choice. **External tables** point at a path you control, for data shared with other tools.
**Volumes** govern non-tabular files, such as the raw CSV and JSON in `landing/`, with the same permissions as
tables; you address them as `/Volumes/cartwise/bronze/landing/...`.

### Reaching storage without keys

Unity Catalog reaches ADLS through objects, not keys in code:

1. The **access connector for Azure Databricks** is a managed identity. Bicep gives it *Storage Blob Data
   Contributor* on the storage account.
2. A **storage credential** in Unity Catalog wraps that identity.
3. An **external location** binds the credential to a path such as `abfss://landing@…/`, and is itself a securable
   object with grants.

```sql
CREATE EXTERNAL LOCATION loc_landing
  URL 'abfss://landing@<you>devcartwise.dfs.core.windows.net/'
  WITH (STORAGE CREDENTIAL cred_cartwise);
CREATE CATALOG cartwise;
CREATE SCHEMA cartwise.bronze;
GRANT USE CATALOG ON CATALOG cartwise TO `trainees`;
```

A notebook can then list or read `landing/` with no key anywhere, and access is controlled by Unity Catalog
grants, which are audited. Older tutorials mount storage with account keys or put SAS tokens in notebooks; those
keys end up in notebook history, Git and screenshots. Do not copy that pattern.

### Permissions

Unity Catalog permissions are hierarchical. To read a table a principal needs `USE CATALOG` on the catalog,
`USE SCHEMA` on the schema and `SELECT` on the table, the same layering as Snowflake's `USAGE` grants. **Grant to
groups, not individuals**, so access follows team membership rather than a list of names nobody maintains.

## 5. Installing your library

The `cartwise_transforms` wheel from day 20 can be installed as a cluster library, added to a job's task
libraries, or, in serverless notebooks, installed per notebook with `%pip install`. Next week's bundle (day 24 and
week 8) builds and attaches it automatically. Checking `cartwise_transforms.__version__` in a notebook proves the
week 4 code now runs in the cloud unchanged.

## Common mistakes

- Building the environment by clicking, then being unable to rebuild it.
- No budget alert, and an all-purpose cluster left running over a weekend.
- Storage account keys or SAS tokens in notebooks.
- Granting permissions to individuals instead of groups.
- Using the legacy Hive metastore or DBFS mounts for new work.
- Running production jobs on all-purpose clusters.

## Check your understanding

1. What does a managed identity remove from your setup?
2. What is the difference between the control plane and the compute plane?
3. Which three objects connect Unity Catalog to an ADLS container without keys?
4. What permissions does a group need to `SELECT` from `cartwise.silver.orders`?
5. Why use job compute or serverless for scheduled work instead of all-purpose clusters?

<details><summary>Answers</summary>

1. Passwords and keys: the resource authenticates as itself.
2. The control plane (Databricks) runs the workspace, scheduler and metadata; the compute plane processes data.
3. The access connector (a managed identity), a storage credential and an external location.
4. `USE CATALOG` on `cartwise`, `USE SCHEMA` on `silver` and `SELECT` on the table.
5. They cost less per DBU and exist only while the job runs.

</details>

## Interview questions

- How would you set up a secure Azure Databricks environment from scratch?
- What is Unity Catalog, and how does it differ from the Hive metastore?
- How do you give Databricks access to ADLS without storing keys?

## Go deeper

- [Azure Databricks: what is Unity Catalog?](https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/)
- [Azure Databricks: connect to cloud object storage using Unity Catalog](https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/)
- [Azure Databricks: compute configuration recommendations](https://learn.microsoft.com/en-us/azure/databricks/compute/cluster-config-best-practices)
- [Bicep documentation](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/overview)
- [Microsoft Learn Databricks exercises](https://github.com/MicrosoftLearning/mslearn-databricks), the lab
  repository behind Microsoft's Databricks learning paths
