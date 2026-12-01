import copy
import tempfile
import unittest
from pathlib import Path

from scripts.api.documents import load_contract, validate_document
from scripts.api.differences import differences
from scripts.api.operations import operation_issues
from scripts.api.compatibility import breaking_changes


def valid_contract():
    return {
        "openapi": "3.1.0", "info": {"title": "fixture", "version": "1"},
        "paths": {"/api/v1/order/detail": {"get": {
            "operationId": "order_detail", "tags": ["order"],
            "summary": "Detail", "description": "Find order",
            "parameters": [{"name": "order_id", "in": "query", "required": True,
                            "description": "Order ID", "schema": {"type": "string"}}],
            "responses": {"200": {"description": "OK", "headers": {"X-Request-ID": {"schema": {"type": "string"}}},
                                  "content": {"application/json": {"schema": {"$ref": "#/components/schemas/OrderDetailResponse"}}}},
                          "500": {"description": "Error", "headers": {"X-Request-ID": {"schema": {"type": "string"}}},
                                  "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}},
                                  "x-error-codes": [{"code": 100009, "type": "INTERNAL_ERROR"}]}},
        }}},
        "components": {"schemas": {
            "OrderDetailResponse": {"type": "object", "properties": {
                "code": {"type": "integer", "const": 0}, "data": {"type": "object", "properties": {"order_id": {"type": "string"}}},
                "error": {"type": "null"}, "message": {"type": "string"}}, "required": ["code", "data", "error", "message"]},
            "ErrorResponse": {"type": "object", "properties": {
                "code": {"type": "integer", "minimum": 100001, "maximum": 999999}, "data": {"type": "null"},
                "error": {"type": "object"}, "message": {"type": "string"}}, "required": ["code", "data", "error", "message"]},
        }},
    }


class DesignTests(unittest.TestCase):
    def test_valid_structure(self):
        contract = valid_contract()
        self.assertEqual(list(validate_document(contract)), [])
        self.assertEqual(list(operation_issues(contract)), [])

    def test_yaml_duplicate_and_missing_reference(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "openapi.yaml"
            path.write_text("openapi: 3.1.0\nopenapi: 3.0.0\n")
            with self.assertRaises(ValueError):
                load_contract(path)
        contract = valid_contract()
        del contract["components"]["schemas"]["OrderDetailResponse"]
        self.assertIn("API002", {issue.rule for issue in validate_document(contract)})

    def test_path_method_operation_and_description_rules(self):
        contract = valid_contract()
        op = contract["paths"].pop("/api/v1/order/detail")["get"]
        op["operationId"] = "wrongID"
        op.pop("description")
        op["parameters"][0]["in"] = "path"
        contract["paths"]["/api/v1/order/{id}"] = {"patch": op}
        self.assertTrue({"API003", "API004", "API005", "API006"} <= {issue.rule for issue in operation_issues(contract)})

    def test_precise_differences(self):
        old = valid_contract()
        new = copy.deepcopy(old)
        new["paths"]["/api/v1/order/detail"]["get"]["parameters"][0]["schema"]["type"] = "integer"
        actual = list(differences(old, new))
        self.assertEqual(len(actual), 1)
        self.assertEqual(actual[0].kind, "MISMATCH")
        self.assertIn("/paths/~1api~1v1~1order~1detail/get/parameters/0/schema/type", actual[0].path)
        self.assertEqual(actual[0].expected, "string")
        self.assertEqual(actual[0].actual, "integer")

    def test_compatibility_removal_and_required_addition(self):
        old = valid_contract()
        new = copy.deepcopy(old)
        operation = new["paths"]["/api/v1/order/detail"]["get"]
        operation["parameters"].append({"name": "required_field", "in": "query", "required": True, "schema": {"type": "string"}})
        self.assertTrue(any("required" in issue.message.lower() for issue in breaking_changes(old, new)))
        self.assertTrue(list(breaking_changes(old, {"paths": {}})))

    def test_compatibility_optional_addition_is_not_breaking(self):
        old = valid_contract()
        new = copy.deepcopy(old)
        new["paths"]["/api/v1/order/detail"]["get"]["parameters"].append({
            "name": "keyword", "in": "query", "required": False, "schema": {"type": "string"}})
        self.assertEqual(list(breaking_changes(old, new)), [])
