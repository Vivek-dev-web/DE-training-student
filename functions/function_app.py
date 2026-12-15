"""Cartwise Azure Functions (day 29), Python v2 programming model.

validate           HTTP POST {container, path, dataset} -> the week 1 validator's JSON report
notify             HTTP POST {run_id, pipeline} -> posts a run summary to a Teams webhook
route_vendor_drop  Blob trigger on vendor-drops/{name}.zip -> unzips into landing/<dataset>/
"""

import io
import json
import logging
import os
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import azure.functions as func
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient

from cartwise_validator.checks import validate as validate_file
from routing import route_for

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)


def _lake() -> BlobServiceClient:
    # LAKE__serviceUri is an identity-based connection setting; no keys in app settings.
    uri = os.environ["LAKE__serviceUri"]  # noqa: SIM112 - Azure's own setting name
    return BlobServiceClient(uri, credential=DefaultAzureCredential())


@app.route(route="validate", methods=["POST"])
def validate(req: func.HttpRequest) -> func.HttpResponse:
    try:
        body = req.get_json()
        container, path, dataset = body["container"], body["path"], body["dataset"]
    except (ValueError, KeyError):
        return func.HttpResponse(
            '{"error": "send container, path and dataset"}', status_code=400, mimetype="application/json"
        )

    blob = _lake().get_blob_client(container, path)
    with tempfile.TemporaryDirectory() as tmp:
        local = Path(tmp) / Path(path).name
        local.write_bytes(blob.download_blob().readall())
        result = validate_file(local, dataset)
    logging.info("validated %s/%s: %s", container, path, result.status)
    # Always 200: ADF branches on the status field, not on the HTTP code.
    return func.HttpResponse(json.dumps(result.to_dict()), mimetype="application/json")


@app.route(route="notify", methods=["POST"])
def notify(req: func.HttpRequest) -> func.HttpResponse:
    body = req.get_json()
    text = f"Cartwise run {body.get('run_id')} of {body.get('pipeline')} finished."
    webhook = os.environ.get("TEAMS_WEBHOOK_URL")  # a Key Vault reference in app settings
    if webhook:
        data = json.dumps({"text": text}).encode()
        urllib.request.urlopen(
            urllib.request.Request(webhook, data, {"Content-Type": "application/json"}), timeout=10
        )
    return func.HttpResponse(json.dumps({"posted": bool(webhook), "text": text}), mimetype="application/json")


@app.blob_trigger(arg_name="drop", path="vendor-drops/{name}.zip", connection="LAKE")
def route_vendor_drop(drop: func.InputStream) -> None:
    landing = _lake().get_container_client("landing")
    with zipfile.ZipFile(io.BytesIO(drop.read())) as z:
        for name in z.namelist():
            target = route_for(name)
            if target is None:
                logging.warning("no route for %s in %s; skipped", name, drop.name)
                continue
            landing.upload_blob(target, z.read(name), overwrite=True)
            logging.info("routed %s -> landing/%s", name, target)
