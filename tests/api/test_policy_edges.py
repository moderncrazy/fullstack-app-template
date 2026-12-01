import tempfile
import unittest
from pathlib import Path

from test_schema_policy import SchemaPolicyTests
from scripts.api.schemas import schema_issues
from scripts.api.error_sources import error_source_issues


class PolicyEdgeTests(unittest.TestCase):
    def contract(self):
        return SchemaPolicyTests().fixture()

    def test_paginated_request_requires_matching_response(self):
        contract = self.contract()
        op = contract["paths"]["/api/v1/order/detail"]["get"]
        op["parameters"] += [
            {"name": "page", "in": "query", "description": "Page", "schema": {"type": "integer", "default": 1, "minimum": 1}},
            {"name": "page_size", "in": "query", "description": "Page size", "schema": {"type": "integer", "default": 20, "minimum": 1, "maximum": 100}},
        ]
        self.assertIn("API014", {issue.rule for issue in schema_issues(contract)})
        data = contract["components"]["schemas"]["OrderDetailData"]
        data["properties"] = {
            "items": {"type": "array", "items": {"type": "string"}},
            "pagination": {"type": "object", "properties": {
                "page": {"type": "integer"}, "page_size": {"type": "integer"}, "total": {"type": "integer"},
                "total_pages": {"type": "integer"}}, "required": ["page", "page_size", "total", "total_pages"]},
        }
        data["required"] = ["items", "pagination"]
        self.assertNotIn("API014", {issue.rule for issue in schema_issues(contract)})

    def test_no_success_response_rejected(self):
        contract = self.contract()
        del contract["paths"]["/api/v1/order/detail"]["get"]["responses"]["200"]
        self.assertIn("API011", {issue.rule for issue in schema_issues(contract)})

    def test_multipart_requires_file_and_json_success(self):
        contract = self.contract()
        operation = contract["paths"]["/api/v1/order/detail"].pop("get")
        operation["parameters"] = []
        operation["operationId"] = "order_upload"
        operation["requestBody"] = {"content": {"multipart/form-data": {"schema": {"type": "object", "properties": {
            "name": {"type": "string"}}}}}}
        contract["paths"] = {"/api/v1/order/upload": {"post": operation}}
        self.assertIn("API018", {issue.rule for issue in schema_issues(contract)})
        fields = operation["requestBody"]["content"]["multipart/form-data"]["schema"]["properties"]
        fields["file"] = {"type": "string", "format": "binary"}
        self.assertNotIn("API018", {issue.rule for issue in schema_issues(contract)})
        operation["responses"]["200"]["content"] = {"text/plain": {"schema": {"type": "string"}}}
        self.assertIn("API018", {issue.rule for issue in schema_issues(contract)})

    def test_download_and_general_stream_are_distinct(self):
        contract = self.contract()
        response = contract["paths"]["/api/v1/order/detail"]["get"]["responses"]["200"]
        response["content"] = {"application/octet-stream": {"schema": {"type": "string", "format": "binary"}}}
        self.assertIn("API018", {issue.rule for issue in schema_issues(contract)})
        response["headers"]["Content-Disposition"] = {"schema": {"type": "string"}}
        self.assertNotIn("API018", {issue.rule for issue in schema_issues(contract)})
        response["content"] = {"text/plain": {"schema": {"type": "string"}}}
        del response["headers"]["Content-Disposition"]
        self.assertNotIn("API018", {issue.rule for issue in schema_issues(contract)})

    def test_business_error_cannot_define_ad_hoc_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            file = root / "backend/app/features/order/services/create.py"
            file.parent.mkdir(parents=True)
            file.write_text('from app.infrastructure.errors.definitions import ErrorDefinition as Def\n'
                            'from app.infrastructure.errors.exceptions import BusinessError\n'
                            'def create(): raise BusinessError(Def(101001, "ORDER_BAD", 409, "bad"))\n')
            self.assertIn("API012", {issue.rule for issue in error_source_issues(root)})
            file.write_text('from app.infrastructure.errors.exceptions import BusinessError\n'
                            'from app.features.order.domain.errors import ORDER_BAD\n'
                            'def create(): raise BusinessError(ORDER_BAD)\n')
            self.assertEqual(list(error_source_issues(root)), [])
