# Quiz 8: Week 8: Git and Azure DevOps

Day 40 · 20 minutes · 15 questions · one answer each.

**1. Which branching model does the course use?**

- A. One branch per environment
- B. Long-lived develop branch
- C. Commit to main
- D. Short feature branches merged to main by pull request

**2. A branch policy on main can require…**

- A. Nothing
- B. Deleting the branch
- C. Only a commit message
- D. A passing build and reviewers before merge

**3. Why does the CI dbt job use a schema like ci_pr_123?**

- A. Security
- B. Speed
- C. Each pull request builds in isolation
- D. It is required by dbt

**4. Slim CI with state:modified+ builds…**

- A. Only tests
- B. Changed models and their children
- C. Everything
- D. Only seeds

**5. Workload identity federation for service connections means…**

- A. Storing a client secret
- B. Using a PAT
- C. Personal accounts
- D. No secret: the pipeline gets a short-lived token

**6. ADF CI/CD with @microsoft/azure-data-factory-utilities…**

- A. Deploys Databricks
- B. Runs dbt
- C. Needs the Publish button
- D. Validates and exports ARM templates from the repo in the pipeline

**7. Why stop ADF triggers before deploying?**

- A. ARM deployment cannot update a started trigger
- B. To save cost
- C. Security
- D. It is faster

**8. Per-environment values for ADF come from…**

- A. ARM parameter files such as adf-config/test.parameters.json
- B. Editing JSON by hand
- C. Key Vault only
- D. Global variables in Git

**9. A deployment job targeting environment cartwise-prod lets you…**

- A. Skip tests
- B. Avoid service connections
- C. Require approvals and checks before it runs
- D. Run on a schedule only

**10. Build once, deploy many means…**

- A. Deploy only to prod
- B. Build in prod
- C. Rebuild per environment
- D. The same artifacts go to test and prod

**11. schemachange applies Snowflake scripts…**

- A. Randomly
- B. Only on Fridays
- C. All every time
- D. Once each, in version order, recorded in a change history table

**12. az deployment group what-if shows…**

- A. What a Bicep deployment would change
- B. Logs
- C. Test results
- D. Costs

**13. A merge conflict is best resolved by…**

- A. Editing the file, testing and committing the resolution
- B. Ignoring it
- C. Force-pushing main
- D. Deleting the other branch

**14. Which file must never be committed?**

- A. local.settings.json with real values
- B. dbt_project.yml
- C. README.md
- D. ci.yml

**15. Semantic versioning: a breaking change bumps…**

- A. Major
- B. Nothing
- C. Minor
- D. Patch
