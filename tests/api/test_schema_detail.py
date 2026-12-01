import unittest

import test_schema_policy
from scripts.api.schemas import schema_issues


class SchemaDetailTests(unittest.TestCase):
    def post_contract(self):
        contract = test_schema_policy.SchemaPolicyTests().fixture()
        operation = contract["paths"]["/api/v1/order/detail"].pop("get")
        operation["operationId"] = "order_create"
        operation["parameters"] = []
        contract["paths"] = {"/api/v1/order/create": {"post": operation}}
        schemas = contract["components"]["schemas"]
        schemas["OrderCreateResponse"] = schemas.pop("OrderDetailResponse")
        operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"] = "#/components/schemas/OrderCreateResponse"
        operation["requestBody"] = {"required": True, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/OrderCreateRequest"}}}}
        schemas["OrderCreateRequest"] = {"type": "object", "additionalProperties": False,
            "properties": {"quantity": {"type": "integer", "description": "数量"}}, "required": ["quantity"]}
        return contract

    def codes(self, contract):
        return {issue.rule for issue in schema_issues(contract)}

    def test_json_fields_must_be_typed_and_described(self):
        contract = self.post_contract()
        self.assertEqual(self.codes(contract), set())
        fields = contract["components"]["schemas"]["OrderCreateRequest"]["properties"]
        fields["quantity"].pop("description")
        fields["raw"] = {"description": "untyped"}
        self.assertTrue({"API006", "API008"} <= self.codes(contract))

    def test_nested_request_object_must_have_explicit_fields(self):
        contract = self.post_contract()
        fields = contract["components"]["schemas"]["OrderCreateRequest"]["properties"]
        fields["detail"] = {"type": "object", "description": "明细"}
        self.assertIn("API008", self.codes(contract))
        fields["detail"] = {"type": "object", "description": "明细", "additionalProperties": False,
            "properties": {"name": {"type": "string", "description": "名称"}}, "required": ["name"]}
        self.assertEqual(self.codes(contract), set())

    def test_error_detail_requires_type_and_fields(self):
        contract = self.post_contract()
        detail = contract["components"]["schemas"]["ErrorDetail"]
        detail["required"] = ["type"]
        self.assertIn("API010", self.codes(contract))
