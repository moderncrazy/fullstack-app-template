"""Regression tests for a real compliant paginated business contract and policy gaps."""
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Annotated, Literal
from datetime import time

from fastapi import Query
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.core.config import Settings
from app.main import create_app
from app.infrastructure.responses import REQUEST_ID, error_declaration
from app.infrastructure.errors.definitions import VALIDATION_ERROR, INTERNAL_ERROR
from app.infrastructure.schemas.pagination import PaginationQuery, Pagination, PaginatedData
from app.infrastructure.schemas.responses import SuccessResponse, success_response
from app.infrastructure.schemas.data_types import BigIntIdResponse, ApiTime

from scripts.checks.api import design_issues
from scripts.api.schemas import schema_issues
from scripts.api.response_validation import response_issues
from scripts.api.models import source_model_issues
from scripts.api.compatibility import breaking_changes
import copy
import test_schema_policy


class OrderListRequest(PaginationQuery):
    sort_by: Literal["created_at", "order_id"] | None = Field(default=None, description="排序字段")
    sort_order: Literal["asc", "desc"] = Field(default="asc", description="排序方向")


class OrderItem(BaseModel):
    order_id: BigIntIdResponse
    local_time: ApiTime


class OrderListResponse(SuccessResponse[PaginatedData[OrderItem]]):
    pass


def example_app(directory):
    app = create_app(Settings.load(environ={"TELEMETRY_ENABLED": "false", "LOG_DIRECTORY": directory}))

    @app.get("/api/v1/order/list", operation_id="order_list", tags=["order"], summary="Orders",
             description="List orders", response_model=OrderListResponse,
             responses={200: {"headers": REQUEST_ID}, 422: error_declaration(VALIDATION_ERROR),
                        500: error_declaration(INTERNAL_ERROR)})
    def orders(request: Annotated[OrderListRequest, Query()]):
        data = PaginatedData[OrderItem](
            items=[OrderItem(order_id=9223372036854775807, local_time=time(10, 30))],
            pagination=Pagination(page=request.page, page_size=request.page_size, total=1, total_pages=1))
        return success_response(OrderListResponse, data)

    return app


class FinalReviewTests(unittest.TestCase):
    def test_real_paginated_contract_uses_public_generic_models(self):
        with tempfile.TemporaryDirectory() as directory:
            app = example_app(directory)
            document = app.openapi()
            self.assertEqual(list(design_issues(document)), [])
            with TestClient(app) as client:
                response = client.get("/api/v1/order/list?page=1")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["data"]["items"][0], {"order_id": "9223372036854775807", "local_time": "10:30:00"})
                self.assertEqual(list(response_issues(document, "/api/v1/order/list", "get", response)), [])

    def test_untyped_success_data_and_inline_enum_are_rejected(self):
        contract = test_schema_policy.SchemaPolicyTests().fixture()
        data = contract["components"]["schemas"]["OrderDetailData"]
        data["properties"]["raw"] = {}
        operation = contract["paths"]["/api/v1/order/detail"]["get"]
        operation["parameters"].append({"name": "state", "in": "query", "description": "State",
                                        "schema": {"anyOf": [{"type": "string", "enum": ["InvalidValue"]}, {"type": "null"}]}})
        codes = {issue.rule for issue in schema_issues(contract)}
        self.assertTrue({"API010", "API016"} <= codes, codes)

    def test_json_response_cannot_opt_out_of_explicit_model(self):
        contract = test_schema_policy.SchemaPolicyTests().fixture()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "backend/app/features/order/api/routes.py"
            path.parent.mkdir(parents=True)
            path.write_text('from fastapi import APIRouter\nrouter = APIRouter(prefix="/api/v1/order")\n'
                            '@router.get("/detail", operation_id="order_detail", response_model=None)\n'
                            'def detail(): pass\n')
            self.assertIn("API009", {issue.rule for issue in source_model_issues(root, contract)})

    def test_path_item_references_cannot_hide_bad_operation(self):
        contract = test_schema_policy.SchemaPolicyTests().fixture()
        operation = contract["paths"].pop("/api/v1/order/detail")
        operation["get"]["operationId"] = "invalid_ID"
        contract["components"]["pathItems"] = {"OrderDetail": operation}
        contract["paths"]["/api/v1/order/detail"] = {"$ref": "#/components/pathItems/OrderDetail"}
        self.assertIn("API005", {issue.rule for issue in design_issues(contract)})


    def test_nullable_reference_compatibility_is_not_hidden(self):
        old = test_schema_policy.SchemaPolicyTests().fixture()
        schemas = old["components"]["schemas"]
        schemas["OrderDetailResponse"]["properties"]["data"] = {"anyOf": [
            {"$ref": "#/components/schemas/OrderDetailData"}, {"type": "null"}]}
        new = copy.deepcopy(old)
        del new["components"]["schemas"]["OrderDetailData"]["properties"]["order_id"]
        self.assertTrue(any("field removed" in issue.message for issue in breaking_changes(old, new)))

    def test_explicit_bigint_id_is_not_an_ordinary_count(self):
        contract = test_schema_policy.SchemaPolicyTests().fixture()
        fields = contract["components"]["schemas"]["OrderDetailData"]["properties"]
        fields["total"] = {"type": "integer", "format": "int64"}
        self.assertNotIn("API016", {issue.rule for issue in schema_issues(contract)})
        fields["order_id"] = {"type": "integer", "format": "int64"}
        self.assertIn("API016", {issue.rule for issue in schema_issues(contract)})
