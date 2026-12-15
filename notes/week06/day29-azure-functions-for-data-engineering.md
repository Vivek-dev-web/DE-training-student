# Day 29 concept notes: Azure Functions for data engineering

*Week 6 · Azure Data Factory and Azure Functions* · Reading time about 12 minutes ·
[Slides](../../slides/week06/day29-azure-functions-for-data-engineering.pdf) · [Lab](../../labs/day29/README.md)

Every platform has small jobs it does badly: validating a file with custom rules, unzipping a vendor drop, calling
an awkward API, posting a message to Teams. **Azure Functions** fill those gaps with small pieces of code that run
on demand without servers. Today the validator you wrote in week 1 becomes a function that Data Factory calls
before loading every file.

## 1. What Functions are for in data work

A **function** is a piece of code that runs when a **trigger** fires: an HTTP request, a new blob, a queue message,
a timer. Azure provides the servers, scales them with demand and, on consumption-style plans, scales them to zero
when idle.

In data platforms they are best used as **glue**:

- Validation and contract checks before a load (today's validator).
- Event-driven file handling: unzip, rename, route or split files as they arrive.
- Calling APIs that ADF's REST connector handles poorly (unusual authentication, complex paging).
- Notifications: post run summaries to Teams or Slack.

They are not the place for heavy transformation. A function processing gigabytes for an hour is fighting its
platform; that is Spark's or Snowflake's job.

## 2. Hosting plans

| Plan | Good for |
| --- | --- |
| Flex Consumption | The default choice for new apps: scales to zero, fast scaling, virtual network support, per-use billing |
| Premium | Always-warm instances (no cold start), longer runs, virtual network |
| Dedicated (App Service) | Running on App Service capacity you already pay for |

Consumption-style plans have **cold starts**: the first request after idle waits a few seconds while an instance
starts. For a validator called before each file load that is irrelevant; for a user-facing API it might matter.
Functions also have time limits per execution on consumption plans; check the current limits and keep each call
short. Plan names and features evolve, so confirm what your region supports in the Functions documentation.

## 3. The Python v2 programming model

In the Python **v2 model**, triggers and bindings are declared with decorators in `function_app.py`, so code and
configuration sit together:

```python
import json
import azure.functions as func
from cartwise_validator.checks import validate as validate_file

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)

@app.route(route="validate", methods=["POST"])
def validate(req: func.HttpRequest) -> func.HttpResponse:
    body = req.get_json()
    # download the blob named in the body to a temp file, then:
    result = validate_file(local_path, body["dataset"])
    return func.HttpResponse(json.dumps(result.to_dict()), mimetype="application/json")
```

The week 1 package is reused unchanged: the function only adapts HTTP in and JSON out. That is the payoff of
keeping logic in `checks.py` and the interface thin (day 5). The course packages the validator into the function
app with `functions/build_package.sh`.

### A design choice worth copying

The validator returns **HTTP 200 with `"status": "FAIL"`** for a bad file, not an HTTP error. A 4xx or 5xx response
makes ADF treat the Azure Function activity itself as failed, indistinguishable from the function being down. A
200 with a status field lets the pipeline branch cleanly: a failed validation is a business outcome, a 500 is an
outage. Reserve HTTP errors for genuinely broken requests (400) and crashes (500).

### Blob triggers

```python
@app.blob_trigger(arg_name="drop", path="vendor-drops/{name}.zip", connection="LAKE")
def route_vendor_drop(drop: func.InputStream) -> None:
    with zipfile.ZipFile(io.BytesIO(drop.read())) as z:
        for name in z.namelist():
            target = route_for(name)            # orders_*.csv -> orders/, events_*.jsonl -> clickstream/
            if target:
                landing.upload_blob(target, z.read(name), overwrite=True)
```

When a vendor drops a zip into `vendor-drops/`, the function unzips it and routes each file to the right landing
folder. The routing rules live in a separate module, `routing.py`, with unit tests that need no Azure at all. For
high volumes, an **Event Grid** based blob trigger reacts faster and more reliably than polling.

## 4. Identity and settings

Functions read configuration from **app settings**, exposed as environment variables (and from
`local.settings.json` when running locally, a file that must never be committed). Two practices keep them clean:

- **Identity-based connections.** A connection named `LAKE` configured with `LAKE__serviceUri` (and, for triggers,
  `LAKE__credential = managedidentity`) makes the function authenticate to storage with its managed identity. No
  connection string, no key.
- **Key Vault references.** A setting whose value is `@Microsoft.KeyVault(SecretUri=...)` is resolved from Key
  Vault at run time, for secrets such as a Teams webhook URL. The app's identity needs the *Key Vault Secrets User*
  role.

The function key that ADF uses to call the validator is itself stored in Key Vault and referenced by ADF's Azure
Function linked service. Nothing secret appears in Git, app settings or pipeline JSON.

## 5. Calling a function from ADF

The **Azure Function activity** posts a body to a function and returns its JSON response as the activity output:

```
Azure Function  af_validate
  function: validate    method: POST
  body: { "container": "landing", "path": "@{item().source_path}", "dataset": "@{item().source_name}" }

If Condition  @equals(activity('af_validate').output.status, 'PASS')
  true : Copy landing -> bronze
  false: Fail  message: @string(activity('af_validate').output.errors)
```

This puts a **quality gate** in front of every file load. Valid files flow through; a file with malformed lines stops
with a message listing them. In the lab, `stores.csv` passes and copies, `events_2026-07-01.jsonl` fails with 2
malformed lines and is not copied, and a zip dropped into `vendor-drops/` appears as files under `landing/`.

The Azure Function activity expects a response within its timeout (about 230 seconds). For longer work, use the
**Durable Functions** pattern, which returns immediately and lets the caller poll for completion, or move the work to
a Databricks job.

## 6. Developing and deploying

Develop locally with the **Azure Functions Core Tools** (`func start`), which runs the app on
`http://localhost:7071` with the same trigger behaviour as Azure. Test the pure Python modules with pytest first,
then the function end to end locally, then deploy with `func azure functionapp publish` or, from week 8, a zip
package deployed by the release pipeline. Application Insights collects logs and traces from every invocation, which
is where `logging` calls from week 1 end up.

## Common mistakes

- Heavy, long-running transformations in a function.
- Returning HTTP errors for business failures, so ADF cannot tell "file bad" from "function down".
- Connection strings and keys in app settings or `local.settings.json` committed to Git.
- Logic written inside the function handler, untestable without Azure.
- Ignoring the activity timeout for slow functions.
- Assuming a blob trigger fires instantly and exactly once in every case; make processing idempotent.

## Check your understanding

1. Give two data engineering jobs that suit Azure Functions and one that does not.
2. Why does the validator return 200 with `"status": "FAIL"`?
3. How does a function read storage without a connection string?
4. Where does ADF get the function key?
5. What do you do if a function call needs longer than the Azure Function activity allows?

<details><summary>Answers</summary>

1. Suits: file validation, unzipping and routing, notifications, awkward API calls. Not: hours of heavy
   transformation.
2. So ADF can branch on a business outcome instead of treating a bad file as an outage.
3. Through an identity-based connection using its managed identity.
4. From Key Vault, through the Azure Function linked service.
5. Use Durable Functions (start, then poll) or move the work to a job on Databricks.

</details>

## Interview questions

- Where do Azure Functions fit in a data platform?
- How do you secure configuration and secrets for a function app?
- How would you add a validation step before loading files in ADF?

## Go deeper

- Microsoft Learn: [Azure Functions overview](https://learn.microsoft.com/en-us/azure/azure-functions/functions-overview),
  [Python developer guide (v2 model)](https://learn.microsoft.com/en-us/azure/azure-functions/functions-reference-python),
  [Flex Consumption plan](https://learn.microsoft.com/en-us/azure/azure-functions/flex-consumption-plan),
  [identity-based connections](https://learn.microsoft.com/en-us/azure/azure-functions/functions-reference#configure-an-identity-based-connection),
  [Azure Function activity in ADF](https://learn.microsoft.com/en-us/azure/data-factory/control-flow-azure-function-activity)
- [Real-time voting data engineering](https://github.com/airscholar/realtime-voting-data-engineering), an
  event-driven Python example project
