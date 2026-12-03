"""Azure Functions entry point for the certification catalogue backend.

- Timer trigger: runs on the 1st of every month at 06:00 UTC.
- HTTP trigger: POST /api/refresh runs the same job on demand (function key required).

Storage access uses managed identity when TABLE_ENDPOINT is set. Locally,
AZURE_STORAGE_CONNECTION_STRING can be used instead.
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone

import azure.functions as func

from catalogue.fetch import fetch_html
from catalogue.parsers import PARSERS
from catalogue.refresh import run_refresh
from catalogue.sources import VENDORS
from catalogue.storage import TableCatalogueStore

app = func.FunctionApp()


def _build_store() -> TableCatalogueStore:
    from azure.data.tables import TableServiceClient

    endpoint = os.environ.get("TABLE_ENDPOINT")
    if endpoint:
        from azure.identity import DefaultAzureCredential

        service = TableServiceClient(endpoint=endpoint, credential=DefaultAzureCredential())
    else:
        service = TableServiceClient.from_connection_string(os.environ["AZURE_STORAGE_CONNECTION_STRING"])
    return TableCatalogueStore(service)


def _run() -> list[dict]:
    results = run_refresh(
        sources=VENDORS,
        fetch=fetch_html,
        parsers=PARSERS,
        store=_build_store(),
        now=datetime.now(timezone.utc),
    )
    summary = [r.__dict__ for r in results]
    for r in summary:
        logging.info("catalogue refresh: %s", json.dumps(r))
    return summary


@app.timer_trigger(schedule="0 0 6 1 * *", arg_name="timer", run_on_startup=False)
def monthly_refresh(timer: func.TimerRequest) -> None:
    _run()


@app.route(route="refresh", methods=["POST"], auth_level=func.AuthLevel.FUNCTION)
def manual_refresh(req: func.HttpRequest) -> func.HttpResponse:
    return func.HttpResponse(json.dumps(_run(), indent=2), mimetype="application/json")
