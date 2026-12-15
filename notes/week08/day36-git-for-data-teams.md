# Day 36 concept notes: Git for data teams

*Week 8 · Deployment with Git and Azure DevOps* · Reading time about 12 minutes ·
[Slides](../../slides/week08/day36-git-for-data-teams.pdf) · [Lab](../../labs/day36/README.md)

Until now you have mostly committed to your own repository. Real data platforms are changed by teams: several
people editing dbt models, ADF pipelines and PySpark code at the same time, with production depending on the
result. Today covers the Git workflow that lets a team change shared code safely: branches, pull requests, merging,
conflicts and protected branches.

## 1. How Git sees your work

```
working tree  --git add-->  staging area  --git commit-->  local repository  --git push-->  remote (Azure Repos)
```

- The **working tree** is the files you edit.
- The **staging area** (index) holds what will go into the next commit, so you can commit some changes and not
  others.
- A **commit** is a snapshot of the whole project plus a message, an author and a pointer to its parent. Commits
  form a history graph.
- The **remote** (Azure Repos or GitHub) is the shared copy everyone pushes to and pulls from.

A **branch** is just a movable pointer to a commit. Creating one is instant and costs nothing, which is why Git
workflows use them freely.

## 2. The everyday loop

```bash
git switch main && git pull                      # start from the latest main
git switch -c feature/fct-sales-margin           # one branch per change
# edit dbt_cartwise/models/marts/fct_sales.sql
git add dbt_cartwise/models/marts/fct_sales.sql
git commit -m "Add gross margin to fct_sales for the finance report"
git push -u origin feature/fct-sales-margin      # then open a pull request into main
```

Habits that keep a team fast:

- **Small branches, small pull requests.** A change to one model with its tests is reviewed in minutes; a week of
  changes across thirty files gets a rubber stamp or sits for days.
- **Commit messages say why.** The diff shows *what* changed. "Add gross margin for the finance report" tells the
  next person why it exists.
- **Pull often.** The longer a branch lives, the more it diverges from main and the harder it is to merge.
- **Link work items.** In Azure DevOps, mentioning `#42` links a commit or pull request to work item 42, which
  later produces release notes (day 40).

## 3. Pull requests

A **pull request (PR)** proposes merging a branch into another, usually main. It is where three things happen:

- **Review**: a colleague reads the diff, asks questions, suggests changes. For data code, good reviewers ask
  about grain, joins that could duplicate rows, tests on new columns, performance and naming.
- **Automated checks**: CI runs lint, unit tests and a dbt build (day 37) and reports the result on the PR.
- **Discussion and history**: the conversation stays attached to the change for anyone who later wonders why.

Reviewing is a skill. Comment on the code, not the person; explain the reason for a request; distinguish
"must fix" from "suggestion"; approve when it is good enough, not when it is how you would have written it.

## 4. Merge or rebase

When a branch is ready, its commits must be combined with main. There are two ways.

| | Merge | Rebase |
| --- | --- | --- |
| What it does | Creates a merge commit joining the two histories | Replays your commits on top of the latest main |
| History | Keeps the branch shape | A straight line |
| Safe on shared branches | Yes | No: it rewrites commits others may already have |
| Typical use | Completing a pull request | Updating your own branch before a PR |

The golden rule: **never rebase commits that others have pulled.** Rewriting shared history forces everyone else
to untangle their copies. Rebasing your own private branch onto the latest main before opening a PR is fine and
keeps history clean. Azure DevOps also offers **squash merge**, which combines a PR's commits into one on main, a
popular choice for keeping main's history readable.

## 5. Merge conflicts

A **conflict** happens when two branches change the same lines differently and Git cannot decide which to keep. Git
marks both versions in the file:

```
<<<<<<< HEAD
       i.line_total - i.quantity * p.cost_price as gross_margin,
=======
       i.line_total * 0.82 as gross_margin_est,
>>>>>>> feature/margin-estimate
```

Resolving it is a **decision, not a mechanical edit**. Here the two branches calculate margin differently; the right
answer might be one, the other or both columns, and it may need a conversation with whoever wrote the other change.
Then:

1. Edit the file to the correct result and delete the markers.
2. `git add` the file and `git commit` to complete the merge.
3. **Run the tests** (`dbt build --select fct_sales`): a conflict resolved into valid but wrong SQL is worse than the
   conflict.

VS Code's merge editor shows both sides and the result side by side, which makes this easier. Conflicts are
normal; frequent large ones mean branches live too long or too many people edit the same files.

## 6. Branching models

**Trunk-based development**: short-lived feature branches merged into `main` frequently, with `main` always
deployable and releases driven by the pipeline. This is the course's choice and the most common for data teams,
because it keeps branches small and integration continuous.

**GitFlow**: long-lived `develop`, `release` and `hotfix` branches alongside `main`. It suits products with slow,
scheduled releases and several versions in support. For a data platform it mostly adds ceremony and merge pain.

ADF has a specific constraint: it works with one **collaboration branch**. Feature branches are for debugging, and
everything deployed comes from `main` (day 38). Trunk-based development fits that model naturally.

## 7. Protecting main

**Branch policies** on `main` make the workflow enforceable rather than a convention:

- Pull request required: direct pushes are rejected.
- Minimum number of reviewers, possibly with **code owners** for folders such as `dbt_cartwise/` or `adf/`.
- Linked work item required.
- **Build validation**: the CI pipeline must pass (day 37).
- Comments must be resolved.

A rejected push (`TF402455: Pushes to this branch are not permitted`) is the policy working, not an error.

## 8. Secrets and Git

Anything committed stays in history, even after the file is deleted. That makes Git the worst place for secrets:

- **`.gitignore` before the first commit**: `.env`, `profiles.yml`, `local.settings.json`, `*.pem`, `*.p8`, local data
  folders, `.venv/`. The course repo's `.gitignore` covers these.
- **If a secret is committed, rotate it first.** Assume it is compromised. Then clean history if you must, knowing
  copies may already exist.
- **Turn on secret scanning** in GitHub or Azure DevOps to catch common key formats before or after they are pushed.

The same rule applies to data: never commit customer data, even samples, unless it is synthetic, like Cartwise.

## Common mistakes

- Long-lived branches that drift far from main.
- Huge pull requests nobody can review properly.
- Rebasing a shared branch.
- Resolving a conflict without running the tests.
- Direct pushes to main because no policy stops them.
- Deleting a committed secret without rotating it.
- Committing generated files such as dbt's `target/` or data extracts.

## Check your understanding

1. What is the staging area for?
2. When is rebasing safe, and when is it not?
3. Why is resolving a conflict a decision rather than an edit?
4. Why does trunk-based development suit ADF?
5. You committed a Snowflake private key yesterday. What do you do first?

<details><summary>Answers</summary>

1. Choosing exactly which changes go into the next commit.
2. Safe on your own unshared branch; not on commits others have pulled.
3. Two people changed the same logic differently; someone must decide which is correct, then test it.
4. ADF deploys from one collaboration branch, and short branches merged into main match that model.
5. Rotate the key: create a new one and disable the old one.

</details>

## Interview questions

- Describe the Git workflow you would use for a data engineering team.
- What is the difference between merge and rebase?
- How do you prevent secrets from ending up in a repository?

## Go deeper

- [Pro Git book](https://git-scm.com/book/en/v2), especially chapter 3 (branching) and chapter 7.6 (rewriting
  history)
- Microsoft Learn: [Azure Repos branch policies](https://learn.microsoft.com/en-us/azure/devops/repos/git/branch-policies),
  [review pull requests](https://learn.microsoft.com/en-us/azure/devops/repos/git/review-pull-requests)
- [Trunk-based development](https://trunkbaseddevelopment.com/)
- [dbt: version control basics](https://docs.getdbt.com/docs/cloud/git/version-control-basics)
