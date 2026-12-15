# Day 26 concept notes: ADF architecture

*Week 6 · Azure Data Factory and Azure Functions* · Reading time about 12 minutes ·
[Slides](../../slides/week06/day26-adf-architecture.pdf) · [Lab](../../labs/day26/README.md)

So far each platform has loaded its own data. Real platforms need something that moves data between systems:
from a database to the lake, from an API to bronze, from the lake to Snowflake, and in the right order. In the
Microsoft ecosystem that tool is **Azure Data Factory (ADF)**, and its successor inside Fabric (week 10) works the
same way. Today you learn its building blocks and set up a factory properly: connected to Git, authenticating
with managed identity, with no secrets stored in it.

## 1. What ADF is for

ADF is a cloud **data integration and orchestration** service. It is very good at three things:

- **Moving data** between more than 90 kinds of source and sink (databases, files, SaaS APIs, cloud storage) with
  the Copy activity.
- **Orchestrating** work across services: copy, then run a Databricks job, then call a function, then run dbt, with
  retries, branching and alerts.
- **Connecting to private and on-premises systems** through integration runtimes.

It can also transform data with mapping data flows (day 30), but heavy transformation usually belongs in
Databricks, Snowflake or dbt. A useful rule: ADF moves and orchestrates; the platforms transform.

## 2. The building blocks

```
Linked service       = how to connect       (an ADLS account, an Azure SQL server, Key Vault)
Dataset              = what to read/write   (a folder, a table, a file pattern)
Activity             = one step             (Copy, Lookup, ForEach, Azure Function, Notebook)
Pipeline             = steps in order       (activities joined by success / failure paths)
Trigger              = when it runs         (schedule, tumbling window, storage event)
Integration runtime  = where it runs        (Azure, self-hosted, Azure-SSIS)
```

A **linked service** is a connection: the endpoint and how to authenticate. Several datasets share one linked
service. A **dataset** points at data inside that connection, ideally parameterised so one dataset serves many
files (day 27). An **activity** is a step, and a **pipeline** chains activities with dependency conditions:
*Succeeded*, *Failed*, *Completed* (either) and *Skipped*. A **trigger** starts pipelines.

Each object is stored as a JSON document. That makes the whole factory reviewable and deployable as code, which
is why Git integration matters (section 6).

## 3. Integration runtimes: where the work happens

The **integration runtime (IR)** is the compute that executes activities.

| Runtime | Use for |
| --- | --- |
| Azure IR (auto-resolve) | Cloud-to-cloud copies and data flows over public endpoints |
| Azure IR in a managed virtual network | Reaching your resources through private endpoints (day 33) |
| Self-hosted IR | On-premises or private-network sources: software you install on a machine inside that network |
| Azure-SSIS IR | Running existing SSIS packages unchanged |

The Azure-SSIS IR is worth knowing for migrations. Organisations moving from on-premises SQL Server can lift and
shift SSIS packages into ADF first, then modernise them gradually. It is a stepping stone, not a destination: it
runs a cluster you pay for whenever it is on.

## 4. Identity: managed identity and Key Vault

Every factory gets a **system-assigned managed identity**, an identity in Entra ID named after the factory.
Instead of storing passwords or keys in linked services, you grant that identity access:

```bash
# let the factory read and write the lake
az role assignment create --assignee <factory-principal-id> \
  --role "Storage Blob Data Contributor" --scope <storage-account-id>
```

```sql
-- in Azure SQL, connected as the Entra admin
CREATE USER [adf-cartwise-<you>] FROM EXTERNAL PROVIDER;
ALTER ROLE db_datareader ADD MEMBER [adf-cartwise-<you>];
ALTER ROLE db_datawriter ADD MEMBER [adf-cartwise-<you>];
```

The linked service then simply says "authenticate with the managed identity". There is nothing to leak, nothing to
rotate and nothing in the JSON in Git. The course's Bicep template makes these role assignments for you, and the
Azure SQL server is set to accept Entra authentication only.

Some systems cannot use Entra identities: an external API key, a Snowflake key pair, a partner's SFTP password.
Those go in **Key Vault**. You create a Key Vault linked service (authenticated by managed identity, with the
*Key Vault Secrets User* role), and other linked services reference secrets by name. The secret value never
appears in the factory. Rotating it in Key Vault takes effect on the next run.

The rule for the whole course: **no passwords or keys in any linked service JSON.** The lab checks it.

## 5. What ADF costs

ADF has no fixed fee for a factory; you pay for what runs:

| Meter | Charged for |
| --- | --- |
| Orchestration | Activity runs, per thousand |
| Data movement | DIU-hours (data integration units) used by Copy activities |
| Pipeline activities | Execution time of activities such as Lookup or Get Metadata on an IR |
| Data flows | vCore-hours of Spark, including cluster start-up and time-to-live |
| Inactive pipelines | A small monthly fee per pipeline with no runs |

Prices vary by region and change, so check the Azure pricing page rather than memorising them. Two patterns explain
most surprising bills: data flow debug sessions or clusters left running, and loops that run thousands of tiny
activities where one bigger activity would do.

## 6. Git mode from the start

A factory can be edited **live** (changes saved directly into the running factory) or in **Git mode**, connected to
an Azure Repos or GitHub repository. Always use Git mode:

- **Collaboration branch** (`main`): reviewed, merged work.
- **Feature branches**: each change is made on its own branch, and **debug runs** happen on that branch without
  touching what is published.
- **Pull requests**: changes are reviewed as JSON diffs before merging.
- **Publish**: turns the collaboration branch into ARM templates and deploys them to the live factory. On day 38
  this step is automated with the `@microsoft/azure-data-factory-utilities` npm package in an Azure DevOps
  pipeline, so test and production factories are deployed from the same templates.

In Git mode the repository is the source of truth. Edits made in the live factory directly are overwritten at the
next publish. The course keeps factory content under `/adf` in the repo.

## 7. ADF and Fabric

Microsoft Fabric includes **Data Factory in Fabric**: pipelines, the Copy activity, copy jobs and Dataflow Gen2. The
concepts you learn this week (activities, parameters, metadata-driven design, triggers) carry over directly, though
connections and some activities differ. Week 10 covers what changes.

## Common mistakes

- Account keys, SAS tokens or passwords in linked services.
- Editing in live mode, then losing work at the next publish.
- Using ADF data flows for transformations that dbt or Databricks would do more cheaply.
- Leaving data flow debug sessions running.
- One dataset per file instead of parameterised datasets.
- Forgetting to grant the factory's identity access, then "fixing" it with a key.

## Check your understanding

1. What is the difference between a linked service and a dataset?
2. When do you need a self-hosted integration runtime?
3. How does a factory authenticate to ADLS without storing a key?
4. Which secrets still belong in Key Vault, and how does ADF read them?
5. Why should a factory be in Git mode?

<details><summary>Answers</summary>

1. A linked service is how to connect; a dataset is which data inside that connection.
2. When the source is on-premises or in a private network the Azure IR cannot reach.
3. With its managed identity, which has a role assignment on the storage account.
4. Credentials for systems that cannot use Entra identities; ADF reads them through a Key Vault linked service.
5. Changes are reviewed in pull requests, debugged on branches and deployed by CI/CD from the repository.

</details>

## Interview questions

- Explain the main components of Azure Data Factory.
- How do you secure credentials in ADF?
- When would you use ADF rather than Databricks Jobs to orchestrate?

## Go deeper

- Microsoft Learn: [introduction to Azure Data Factory](https://learn.microsoft.com/en-us/azure/data-factory/introduction),
  [integration runtime](https://learn.microsoft.com/en-us/azure/data-factory/concepts-integration-runtime),
  [managed identity for Data Factory](https://learn.microsoft.com/en-us/azure/data-factory/data-factory-service-identity),
  [store credentials in Azure Key Vault](https://learn.microsoft.com/en-us/azure/data-factory/store-credentials-in-key-vault),
  [source control](https://learn.microsoft.com/en-us/azure/data-factory/source-control)
- [Azure Data Factory workshop](https://github.com/Microsoft-USEduAzure/Azure-Data-Factory-Workshop), a hands-on
  Microsoft workshop
- [Azure Data Factory cookbook, second edition](https://github.com/PacktPublishing/Azure-Data-Factory-Cookbook-Second-Edition),
  example code from the Packt book (MIT)
