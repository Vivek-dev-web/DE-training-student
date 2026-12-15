# Day 26: ADF architecture

*Week 6 · Azure Data Factory and Azure Functions · Day 26* · [Slides (PDF)](../../slides/week06/day26-adf-architecture.pdf) · [Concept notes](../../notes/week06/day26-adf-architecture.md)

Set up Azure Data Factory properly from day one: Git-connected, managed identity everywhere, no secrets stored in the factory.

## Objectives

- Name ADF’s building blocks and how they connect
- Choose an integration runtime
- Authenticate with managed identity and Key Vault
- Estimate what a pipeline run costs
- Connect the factory to Git

## Lab: Factory wired to ADLS, Key Vault and Azure SQL

Time: about 2 hours.

1. Create the factory and connect it to your repo under /adf
2. Grant the factory identity access to storage, Key Vault and Azure SQL
3. Create linked services for ADLS, Key Vault and Azure SQL using managed identity
4. Run control/azure_sql_source.sql to create dbo.orders
5. Create a parameterised ADLS dataset (container, folder, file)
6. Commit to a feature branch and open a pull request

### Done when

- [ ] Three linked services test OK
- [ ] No passwords or keys in any linked service JSON
- [ ] PR shows the factory JSON

## Checkpoint: What your repo should hold

```
adf/
  factory/adf-cartwise-<you>.json
  linkedService/ls_adls.json        "authenticationType": none (managed identity)
  linkedService/ls_keyvault.json
  linkedService/ls_sql.json
  dataset/ds_adls_generic.json      parameters: container, folder, file
```

## Reference: today's demo (Create a Git-connected factory)

```
az datafactory create -g rg-cartwise-<you> -n adf-cartwise-<you> -l centralindia

ADF Studio > Manage > Git configuration
  Repository type : Azure DevOps Git (or GitHub)
  Collaboration   : main
  Root folder     : /adf

Manage > Linked services > New > Azure Data Lake Storage Gen2
  Authentication  : System-assigned managed identity  -> Test connection: OK
```

## Code in this repo

- [`adf/`](../../adf/)
- [`data/control/`](../../data/control/)

Previous: [Day 25](../day25/README.md) · Next: [Day 27](../day27/README.md)
