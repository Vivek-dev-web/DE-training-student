# Day 36: Git for data teams

*Week 8 · Deployment with Git and Azure DevOps · Day 36* · [Slides (PDF)](../../slides/week08/day36-git-for-data-teams.pdf) · [Concept notes](../../notes/week08/day36-git-for-data-teams.md)

Branches, pull requests and merge conflicts: how a data team changes shared code without breaking it.

## Objectives

- Work on feature branches and open pull requests
- Choose merge or rebase
- Resolve a merge conflict
- Protect main with branch policies
- Keep secrets out of history

## Lab: Team repo with protected main

Time: about 2 hours.

1. Create a team project and repo in Azure DevOps; push the course work
2. Add .gitignore for Python, dbt, Databricks and secrets
3. Set branch policies on main: PR required, 1 reviewer, linked work item
4. Pairs edit the same dbt model on two branches
5. Merge one PR, then resolve the conflict in the other
6. Review each other’s PR with at least one comment

### Done when

- [ ] Direct pushes to main are blocked
- [ ] A conflict resolved and merged
- [ ] Both PRs reviewed

## Checkpoint: Checks

```
git push origin main
# ! [remote rejected] main -> main (TF402455: Pushes to this branch are not permitted;
#   you must use a pull request to update this branch.)

git log --oneline --graph -6      # shows both feature branches merged
```

## Reference: today's demo (Resolve a dbt merge conflict)

```
git switch -c feature/margin-estimate     # trainee B
git switch -c feature/fct-sales-margin    # trainee A
# both edit the same line of fct_sales.sql, A merges first
git switch feature/margin-estimate && git pull origin main
# CONFLICT (content): Merge conflict in models/marts/fct_sales.sql
```

## Code in this repo

- [`pipelines/ci.yml`](../../pipelines/ci.yml)
- [`.github/workflows/checks.yml`](../../.github/workflows/checks.yml)

Previous: [Day 35](../day35/README.md) · Next: [Day 37](../day37/README.md)
