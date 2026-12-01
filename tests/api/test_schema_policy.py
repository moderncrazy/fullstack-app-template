import copy
import unittest

from test_design import valid_contract
from scripts.api.schemas import schema_issues
from scripts.api.errors import definition_issues, contract_error_issues, RegisteredError


class SchemaPolicyTests(unittest.TestCase):
    def fixture(self):
        contract = valid_contract()
        schemas = contract["components"]["schemas"]
        schemas["OrderDetailData"] = {"type": "object", "properties": {
            "order_id": {"type": "string", "description": "订单 ID", "format": "bigint-id"},
        }, "required": ["order_id"]}
        schemas["OrderDetailResponse"]["properties"]["data"] = {"$ref": "#/components/schemas/OrderDetailData"}
        schemas["ErrorDetail"] = {"type": "object", "properties": {
            "type": {"type": "string"}, "fields": {"anyOf": [{"type": "array", "items": {"type": "object"}}, {"type": "null"}]},
        }, "required": ["type", "fields"]}
        schemas["ErrorResponse"]["properties"]["error"] = {"$ref": "#/components/schemas/ErrorDetail"}
        return contract

    def codes(self, contract):
        return {item.rule for item in schema_issues(contract)}

    def test_valid_envelope_and_schema(self):
        self.assertEqual(self.codes(self.fixture()), set())

    def test_response_invalid_and_status(self):
        contract = self.fixture()
        response = contract["components"]["schemas"]["OrderDetailResponse"]
        response["properties"]["code"]["const"] = 1
        op = contract["paths"]["/api/v1/order/detail"]["get"]
        op["responses"]["201"] = op["responses"].pop("200")
        self.assertTrue({"API010", "API011"} <= self.codes(contract))

    def test_invalid_id_and_enum(self):
        contract = self.fixture()
        data = contract["components"]["schemas"]["OrderDetailData"]
        data["properties"]["order_id"]["type"] = "integer"
        data["properties"]["bad_enum"] = {"type": "string", "enum": ["NotSnake"]}
        self.assertIn("API016", self.codes(contract))

    def test_bad_query_sort_and_pagination(self):
        contract = self.fixture()
        op = contract["paths"]["/api/v1/order/detail"]["get"]
        op["parameters"] += [
            {"name": "page", "in": "query", "schema": {"type": "integer", "default": 0}},
            {"name": "sort_by", "in": "query", "schema": {"type": "string"}},
        ]
        self.assertTrue({"API014", "API015"} <= self.codes(contract))

    def test_file_and_sse_require_matching_headers(self):
        contract = self.fixture()
        response = contract["paths"]["/api/v1/order/detail"]["get"]["responses"]["200"]
        response["content"] = {"text/event-stream": {"schema": {"type": "string"}}}
        self.assertIn("API018", self.codes(contract))
        response["headers"]["Cache-Control"] = {"schema": {"type": "string"}}
        self.assertEqual(self.codes(contract), set())


class ErrorPolicyTests(unittest.TestCase):
    def test_registry_and_declared_errors(self):
        entry = RegisteredError(100009, "INTERNAL_ERROR", 500, "system", "definitions.py", 1)
        contract = valid_contract()
        self.assertEqual(list(definition_issues([entry], {"system": 100})), [])
        self.assertEqual(list(contract_error_issues(contract, [entry])), [])
        duplicate = RegisteredError(100009, "DUPLICATE", 500, "system", "definitions.py", 2)
        self.assertIn("API012", {item.rule for item in definition_issues([entry, duplicate], {"system": 100})})
        contract["paths"]["/api/v1/order/detail"]["get"]["responses"]["500"]["x-error-codes"][0]["code"] = 100001
        self.assertIn("API013", {item.rule for item in contract_error_issues(contract, [entry])})
