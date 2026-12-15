# Day 29: Azure Functions for data engineering

*Week 6 · Azure Data Factory and Azure Functions · Day 29* · [Slides (PDF)](../../slides/week06/day29-azure-functions-for-data-engineering.pdf) · [Concept notes](../../notes/week06/day29-azure-functions-for-data-engineering.md)

Your week 1 validator becomes a serverless function that ADF calls before every load.

## Objectives

- Explain function apps, hosting plans and triggers
- Write HTTP and Blob-triggered functions in the Python v2 model
- Deploy from VS Code
- Call a function from ADF and branch on its answer
- Keep settings in Key Vault

## Lab: Validator and router functions

Time: about 2 hours.

1. Create a function app (Python, Flex Consumption) with managed identity
2. Wrap your week 1 validator in an HTTP function; test locally, then deploy
3. Add the blob-triggered router for vendor-drops/*.zip
4. Store any secret in Key Vault and reference it in app settings
5. Call the validator from pl_load_one before each FILE copy
6. Upload a corrupt file and watch the pipeline stop it

### Done when

- [ ] Both functions deployed
- [ ] ADF skips a corrupt file with a clear message
- [ ] No secrets in app settings

## Checkpoint: Expected behaviour

| Input | Result |
| --- | --- |
| stores.csv | PASS, copy runs |
| events_2026-07-01.jsonl | FAIL: 2 malformed lines, copy skipped |
| A zip in vendor-drops/ | Files appear under landing/ |

## Reference: today's demo (Deploy and call the validator)

```
func init cartwise-func --python
func start                                   # test locally on http://localhost:7071
az functionapp create ... --flexconsumption-location centralindia --runtime python
func azure functionapp publish func-cartwise-<you>

curl -X POST "https://func-cartwise-<you>.azurewebsites.net/api/validate?code=<key>" \
  -d '{"container":"landing","path":"clickstream/events_2026-07-01.jsonl","dataset":"clickstream"}'
# {"rows": 2178, "errors": ["2 malformed lines"], "status": "FAIL"}
```

## Code in this repo

- [`functions/`](../../functions/)
- [`adf/pipeline/pl_load_one.json`](../../adf/pipeline/pl_load_one.json)

Previous: [Day 28](../day28/README.md) · Next: [Day 30](../day30/README.md)
