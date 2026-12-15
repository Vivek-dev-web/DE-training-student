# Azure Functions (day 29)

```bash
cp local.settings.example.json local.settings.json      # never commit local.settings.json
./build_package.sh                                       # vendors the week 1 validator
func start                                               # local test on http://localhost:7071
func azure functionapp publish func-<you>dev-cartwise    # or deploy func.zip from the pipeline (day 39)
```

App settings: `LAKE__serviceUri` (identity-based connection; grant the app's identity Storage Blob Data
Contributor), `LAKE__credential=managedidentity` for the blob trigger, and `TEAMS_WEBHOOK_URL` as a Key Vault
reference. Put the `validate` function key in Key Vault as `func-validate-key` for ADF's `ls_function`.
