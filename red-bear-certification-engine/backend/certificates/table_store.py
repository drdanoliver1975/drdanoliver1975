"""Azure Table Storage adapter for certificate records.

One row per certificate: PartitionKey is fixed, RowKey is the certificate ID.
Implements the CertificateStore interface used by CertificateService and the
public verification lookup.
"""

from __future__ import annotations

import json
from typing import Any

PARTITION = "certificate"


class TableCertificateStore:
    def __init__(self, table_client: Any):
        self._table = table_client

    def get(self, cert_id: str) -> dict[str, Any] | None:
        try:
            entity = self._table.get_entity(partition_key=PARTITION, row_key=cert_id)
        except Exception as exc:  # azure.core.exceptions.ResourceNotFoundError
            if type(exc).__name__ == "ResourceNotFoundError":
                return None
            raise
        return json.loads(entity["record"])

    def put(self, cert_id: str, record: dict[str, Any]) -> None:
        self._table.upsert_entity({
            "PartitionKey": PARTITION,
            "RowKey": cert_id,
            "record": json.dumps(record, sort_keys=True),
        })

    def scan(self) -> list[dict[str, Any]]:
        entities = self._table.query_entities(query_filter=f"PartitionKey eq '{PARTITION}'")
        return [json.loads(e["record"]) for e in entities]
