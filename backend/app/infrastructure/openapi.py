"""Include the registered public error identities in the actual OpenAPI document."""
from fastapi import FastAPI

from app.infrastructure.errors.definitions import PUBLIC_ERRORS


class ContractApplication(FastAPI):
    def openapi(self) -> dict[str, object]:
        document: dict[str, object] = super().openapi()
        document["x-public-errors"] = [
            {"code": definition.code, "type": definition.type, "http_status": definition.http_status}
            for definition in PUBLIC_ERRORS
        ]
        return document
