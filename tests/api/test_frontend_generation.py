import unittest

from scripts.api.frontend_errors import render_public_errors
from test_design import valid_contract


class FrontendGenerationTests(unittest.TestCase):
    def test_generation_uses_only_the_authority_yaml(self):
        contract = valid_contract()
        contract["x-public-errors"] = [
            {"code": 100011, "type": "UPSTREAM_ERROR", "http_status": 502},
            {"code": 100009, "type": "INTERNAL_ERROR", "http_status": 500},
        ]
        output = render_public_errors(contract)
        self.assertIn("INTERNAL_ERROR: { code: 100009, type: 'INTERNAL_ERROR', httpStatus: 500 }", output)
        self.assertIn("UPSTREAM_ERROR: { code: 100011, type: 'UPSTREAM_ERROR', httpStatus: 502 }", output)
        self.assertLess(output.index("INTERNAL_ERROR:"), output.index("UPSTREAM_ERROR:"))

    def test_generation_rejects_duplicate_error_identity(self):
        contract = valid_contract()
        entry = {"code": 100009, "type": "INTERNAL_ERROR", "http_status": 500}
        contract["x-public-errors"] = [entry, entry]
        with self.assertRaises(ValueError):
            render_public_errors(contract)


    def test_operation_specific_error_constants_come_from_contract(self):
        contract = valid_contract()
        contract["x-public-errors"] = [{"code": 100009, "type": "INTERNAL_ERROR", "http_status": 500}]
        operation = contract["paths"]["/api/v1/order/detail"]["get"]
        operation["responses"]["404"] = {"x-error-codes": [{"code": 101001, "type": "ORDER_NOT_FOUND"}]}
        output = render_public_errors(contract)
        self.assertIn("export const OPERATION_ERRORS = {", output)
        self.assertIn("  order_detail: {", output)
        self.assertIn("ORDER_NOT_FOUND: { code: 101001, type: 'ORDER_NOT_FOUND', httpStatus: 404 }", output)
