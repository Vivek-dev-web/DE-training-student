# Day 50 concept notes: Governance, CI/CD and DP-700

*Week 10 · Microsoft Fabric* · Reading time about 12 minutes ·
[Slides](../../slides/week10/day50-governance-ci-cd-and-dp-700.pdf) · [Lab](../../labs/day50/README.md)

The final day gives Fabric the same treatment as every other platform in the course: control who sees what, put every
item in Git, promote changes through environments instead of editing production, and watch the cost. Then it maps the
course to the DP-700 exam so you know what to revise.

## 1. Workspace roles

Access in Fabric starts at the **workspace**:

| Role | Can |
| --- | --- |
| Admin | Everything, including managing access and deleting the workspace |
| Member | Add people (except admins), edit and share items |
| Contributor | Create, edit and delete items |
| Viewer | Read items and, through them, data |

Assign roles to **Entra ID groups**, not individuals, as everywhere else in the course. Workspace roles are broad:
everyone with Contributor can change every item. Separating workspaces by environment (dev, test, production) and by
team is the first layer of control.

**Item permissions** narrow access further: you can share a single report or lakehouse with someone who has no
workspace role, granting read, read data or build permissions on that item only.

## 2. Protecting data inside a workspace

Roles decide who can open items. Finer data protection decides what they see inside them:

- **OneLake security** (OneLake data access roles) grants access to specific **folders and tables** in a lakehouse,
  so different groups see different data in one lakehouse. The lab limits a group to the gold tables. Some of these
  capabilities are newer, so check their current status and how they apply across engines.
- **Warehouse security** uses familiar T-SQL features: object permissions, **row-level security**, **column-level
  security** and **dynamic data masking**, the same ideas as Snowflake's policies (day 12) and Unity Catalog's masks
  and row filters (day 25).
- **Semantic model security** uses row-level security roles in Power BI so report users see only their region.
- **Sensitivity labels** from **Microsoft Purview** (Confidential, Highly Confidential) classify items, and the labels
  travel with data exported to Excel or PowerPoint. Purview also catalogues Fabric items and shows lineage.

Across Snowflake, Databricks and Fabric the vocabulary differs and the design is the same: grant to groups, least
privilege, protect sensitive columns, filter rows by attribute, label and audit.

## 3. Git integration

A Fabric workspace can connect to an **Azure DevOps** or **GitHub** repository:

```
Workspace settings > Git integration
  Provider : Azure DevOps     Repo: cartwise     Branch: main     Folder: /fabric/workspace
  Commit   : items serialised as folders (notebooks, pipelines, lakehouse definitions, semantic models, reports)
  Update   : pull other people's changes into the workspace
```

Each item is stored as a folder of text files, for example `nb_build_gold.Notebook/` containing the notebook source.
Changes are committed from the workspace or pulled into it, and the source-control panel shows what differs.

Two points are often misunderstood:

- **Git holds item definitions, not data.** A lakehouse's tables and files are not in the repository; the code and
  pipelines that build them are.
- **One workspace, one branch.** For feature work, the usual pattern is to **branch out** to a separate personal or
  feature workspace connected to a feature branch, then merge through a pull request into main. That is the same
  trunk-based flow as week 8, with workspaces playing the role ADF's debug branches played.

## 4. Deployment pipelines

Fabric **deployment pipelines** promote content between workspaces that represent stages:

```
Deployment pipeline dp_cartwise
   Development  --deploy-->  Test  --deploy-->  Production
   ws-cartwise-dev           ws-cartwise-test     ws-cartwise-prod
```

- The **compare view** shows which items are new, changed or missing in the next stage before you deploy.
- **Deployment rules** change settings per stage, such as which lakehouse a semantic model points at or a data source
  connection, the Fabric equivalent of ADF's parameter files (day 38).
- Deploying copies item definitions, not data. Test workspaces build their own data by running their pipelines.
- **Fabric REST APIs** and command-line tools let Azure DevOps or GitHub Actions run deployments, so you can add the
  approvals, branch checks and audit history from week 8.

Many teams combine both mechanisms: Git integration on the development workspace for collaboration and review, and
deployment pipelines (or API-driven releases) for promotion to test and production. Whichever you choose, the
principle from week 8 holds: nobody edits production directly.

## 5. Watching capacity

Because every workload shares one capacity (day 46), cost and performance management means watching **capacity units**:

- The **Fabric Capacity Metrics app** shows CU consumption over time, by workspace, item and operation, and whether
  smoothing or throttling occurred.
- **Interactive** operations (report queries) and **background** operations (Spark jobs, pipeline runs, refreshes) are
  accounted differently; heavy background jobs can still crowd out interactive users when a capacity is too small.
- Levers include scheduling heavy jobs off-peak, optimising tables and queries, separating critical workloads onto
  their own capacity, scaling the SKU, and pausing pay-as-you-go capacities when idle.

Reviewing the week's CU use in the metrics app is part of graded lab 8, the same habit as checking credits on day 12 and
DBUs on day 25.

## 6. DP-700 at a glance

| Fact | Detail |
| --- | --- |
| Exam | DP-700: Implementing Data Engineering Solutions Using Microsoft Fabric |
| Skill areas | Implement and manage an analytics solution; ingest and transform data; monitor and optimise an analytics solution |
| Format | About 100 minutes; a score of 700 out of 1,000 to pass |
| Course coverage | Week 10 directly; weeks 4–8 for Spark, SQL, KQL, pipelines, security and CI/CD skills |

How the course maps to the skill areas:

- **Implement and manage**: workspaces, capacities, security and governance, Git and deployment pipelines (days 46 and
  50).
- **Ingest and transform**: pipelines, copy jobs, mirroring, Dataflow Gen2, Spark notebooks, T-SQL in the warehouse,
  streaming with eventstreams and KQL (days 47–49, building on weeks 4–7).
- **Monitor and optimise**: capacity metrics, Spark and table optimisation, pipeline monitoring and error handling
  (days 47 and 50, building on days 19 and 34).

Microsoft updates the skills outline regularly. Read the current study guide before booking, use the free Microsoft
Learn practice assessment, and practise every skill hands-on in a trial workspace rather than only reading about it.

## 7. Course wrap-up

Over ten weeks you have built one company's data platform on Snowflake, Databricks, Azure Data Factory and Fabric, with
the same data and the same checkpoint numbers everywhere: 232,544 order lines, 51,314,271.81 INR. The tools will keep
changing names and features. The ideas you used on every platform will not: keep raw data, model with a clear grain,
make loads incremental and idempotent, test data as well as code, govern by group and least privilege, deploy
everything as code through environments, and measure before you optimise.

## Common mistakes

- Granting workspace roles to individuals.
- Giving Contributor to everyone who needs to read one report.
- Expecting data to travel through Git or deployment pipelines.
- Developing directly in the production workspace.
- No deployment rules, so test points at development data.
- Never opening the Capacity Metrics app until throttling starts.

## Check your understanding

1. What is the difference between a workspace role and an item permission?
2. How can two groups see different tables in one lakehouse?
3. What does Fabric Git integration store, and what does it not store?
4. What do deployment rules do?
5. Which DP-700 skill area covers capacity metrics and Spark optimisation?

<details><summary>Answers</summary>

1. A workspace role applies to every item in the workspace; an item permission grants access to one item.
2. With OneLake data access roles scoped to specific tables or folders.
3. Item definitions such as notebooks, pipelines and models; not lakehouse data.
4. Change stage-specific settings, such as connections and lakehouse bindings, when content is deployed.
5. Monitor and optimise an analytics solution.

</details>

## Interview questions

- How do you secure data in Microsoft Fabric?
- How would you implement CI/CD for a Fabric workspace?
- How do you monitor and control Fabric capacity usage?

## Go deeper

- Microsoft Learn: [workspace roles](https://learn.microsoft.com/en-us/fabric/fundamentals/roles-workspaces),
  [OneLake security](https://learn.microsoft.com/en-us/fabric/onelake/security/get-started-security),
  [Git integration](https://learn.microsoft.com/en-us/fabric/cicd/git-integration/intro-to-git-integration),
  [deployment pipelines](https://learn.microsoft.com/en-us/fabric/cicd/deployment-pipelines/intro-to-deployment-pipelines),
  [Capacity Metrics app](https://learn.microsoft.com/en-us/fabric/enterprise/metrics-app),
  [DP-700 study guide](https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/dp-700)
- [Fabric DataOps patterns](https://github.com/kerski/fabric-dataops-patterns), CI/CD and testing patterns for
  Fabric (MIT)
- [Fabric accelerator](https://github.com/bennyaustin/fabric-accelerator), a metadata-driven Fabric framework
  (GPL-2.0: read for ideas, do not copy code into the course)
