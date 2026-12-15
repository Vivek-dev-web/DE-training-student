# Day 33 concept notes: Security and networking

*Week 7 · ADF advanced features and integration* · Reading time about 12 minutes ·
[Slides](../../slides/week07/day33-security-and-networking.pdf) · [Lab](../../labs/day33/README.md)

Identity (who may access data) has been part of every week. Today adds the network: **from where** data can be
reached. Most enterprises require that storage, databases and key vaults are not reachable from the public
internet at all. You take the Cartwise platform private with a managed virtual network and private endpoints,
connect an on-premises source through a self-hosted runtime, and see where Microsoft Purview fits in governance.

## 1. Defence in depth

Security works in layers, so a failure in one does not expose everything:

- **Identity**: Entra ID, managed identities, role assignments, Unity Catalog and Snowflake grants.
- **Secrets**: Key Vault, never secrets in code or configuration.
- **Network**: which networks can reach a service at all.
- **Data**: masking, row filters, encryption, classification.
- **Monitoring**: audit logs and alerts (day 34).

Network controls matter because identity alone is not enough. A leaked SAS token or a misconfigured permission on a
publicly reachable storage account can be used from anywhere in the world. If the account is not reachable from
the internet, the same mistake is far less dangerous.

## 2. Three ways traffic reaches a service

| Option | How it works | Exposure |
| --- | --- | --- |
| Public endpoint | The service answers on a public address to anyone who authenticates | Open to the internet, protected only by identity and keys |
| Firewall rules / service endpoints | The public address only accepts traffic from listed IP ranges or Azure virtual networks | Better, but still a public address |
| Private endpoint | The service gets a private IP address inside your virtual network; public access can be switched off | Not reachable from the internet at all |

A **private endpoint** is a network interface in your virtual network that maps to one specific resource, such as
the `dfs` endpoint of one storage account. Traffic to it stays on Microsoft's backbone network. **Private DNS** makes
the service's normal name (`stcartwise.dfs.core.windows.net`) resolve to the private IP from inside the network, so
applications need no changes. DNS is where most private endpoint problems come from: if a name still resolves to the
public IP, traffic goes the public way and fails once public access is disabled.

## 3. ADF's managed virtual network

ADF's default Azure integration runtime runs in a shared Microsoft network and reaches your resources over public
endpoints. A **managed virtual network** gives your factory its own isolated network, managed by Microsoft, and
**managed private endpoints** from it to your resources:

```
ADF Studio > Manage > Integration runtimes > New > Azure
  Virtual network configuration: Enable
Manage > Managed private endpoints > New
  Azure Data Lake Storage Gen2 -> st<you>devcartwise (dfs)
  Azure Key Vault              -> kv-<you>-cartwise
  Azure SQL Database           -> sql-<you>-cartwise
Each target resource > Networking > Private endpoint connections > Approve
```

The resource owner must **approve** each private endpoint, which is a deliberate control: nobody can attach a
private connection to your storage without consent. Linked services then use the managed VNet integration runtime,
and data flows run inside the managed network too. With storage public access switched off, your laptop is refused
but ADF still copies successfully through the private endpoint. The lab proves both.

Two practical notes. The managed VNet runtime has a slower start than the default runtime, which adds a little to
short pipelines. And other services need their own private paths: Databricks uses VNet injection or its own private
link, Snowflake uses Azure Private Link on Business Critical edition, and Functions on Flex Consumption or Premium
can integrate with a virtual network.

## 4. Self-hosted integration runtime

Some data lives where no cloud service can reach: a SQL Server in a company data centre, files on a network share, a
database behind a corporate firewall. A **self-hosted integration runtime (SHIR)** is software you install on a
Windows machine inside that network:

| Step | Detail |
| --- | --- |
| Install | On a Windows machine that can see the source (your laptop in the lab) |
| Register | Paste an authentication key from ADF Studio |
| Connectivity | Outbound only, over HTTPS (port 443): no inbound firewall rules needed |
| High availability | Up to four nodes can share one runtime for failover and scale |
| File sources | The runtime's service account needs read access to the files or share |

Because the runtime calls out to Azure rather than Azure calling in, network teams usually accept it more easily
than opening inbound ports. Treat the machine as part of the data platform: patch it, monitor it, size it for the
data volume, and plan for it being offline. The same machine-based approach exists in Fabric as the **on-premises
data gateway**.

## 5. Secrets, again

Anything that cannot use an Entra identity still goes in Key Vault, referenced by linked services:

```json
"privateKey": {
  "type": "AzureKeyVaultSecret",
  "store": { "referenceName": "ls_keyvault", "type": "LinkedServiceReference" },
  "secretName": "snowflake-private-key"
}
```

Secrets are read at run time, so rotating one in Key Vault takes effect on the next run without editing or
redeploying the factory. Grant the factory *Key Vault Secrets User* on the vault and nothing broader. Key Vault
itself should sit behind a private endpoint, with access logged.

## 6. Microsoft Purview

**Microsoft Purview** is Microsoft's data governance service across the whole estate, not one platform:

- **Data map and catalog**: scans sources such as ADLS, Azure SQL, Snowflake and Databricks to build a searchable
  inventory of data assets.
- **Lineage**: connect a Data Factory and copy and data flow lineage appears automatically.
- **Classification**: detects sensitive data such as email addresses and phone numbers during scans.

It complements platform catalogues: Unity Catalog governs Databricks in depth, Snowflake Horizon governs Snowflake,
and Purview gives a cross-platform view for governance teams. This course covers it at overview level.

## 7. Security as a habit

Most data breaches come from simple mistakes: a public container, a key in a repository, an over-broad permission.
Checklists that make the secure way the default prevent most of them: private endpoints and public access off,
managed identities everywhere, secrets only in Key Vault, least-privilege roles granted to groups, and audit logs
on. Test each control by trying to break it, as the lab does by listing storage from a laptop.

## Common mistakes

- Relying only on identity while storage is reachable from the internet.
- Creating private endpoints but forgetting DNS, so traffic still goes public.
- Forgetting to approve managed private endpoints.
- Switching public access off and breaking tools nobody moved to private paths.
- An unmonitored self-hosted runtime on a single machine with no failover.
- Granting the factory broad roles on Key Vault.

## Check your understanding

1. What does a private endpoint change about how a storage account is reached?
2. Why must managed private endpoints be approved?
3. Why do network teams usually accept a self-hosted integration runtime?
4. What happens to the factory when you rotate a secret in Key Vault?
5. How does Purview differ from Unity Catalog?

<details><summary>Answers</summary>

1. It gets a private IP in your network, and public access can be switched off entirely.
2. So the resource owner controls which private connections reach their resource.
3. It needs only outbound HTTPS; no inbound ports are opened.
4. Nothing needs editing; the next run reads the new value.
5. Purview catalogues and traces lineage across many platforms; Unity Catalog governs Databricks in depth.

</details>

## Interview questions

- How would you secure an Azure data platform at the network level?
- How do you connect ADF to an on-premises database?
- What is the difference between a service endpoint and a private endpoint?

## Go deeper

- Microsoft Learn: [ADF managed virtual network](https://learn.microsoft.com/en-us/azure/data-factory/managed-virtual-network-private-endpoint),
  [self-hosted integration runtime](https://learn.microsoft.com/en-us/azure/data-factory/create-self-hosted-integration-runtime),
  [what is a private endpoint?](https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-overview),
  [Azure security baseline for Data Factory](https://learn.microsoft.com/en-us/security/benchmark/azure/baselines/data-factory-security-baseline),
  [Microsoft Purview overview](https://learn.microsoft.com/en-us/purview/purview)
- [Automated data pipeline for cloud migration](https://github.com/CyberNexusX/Automated-Data-Pipeline-for-Cloud-Migration),
  an example on-premises to Azure project
