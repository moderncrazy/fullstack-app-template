import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from scripts.api.models import source_model_issues
from scripts.api.security import security_issues
from test_design import valid_contract


class ModelPolicyTests(unittest.TestCase):
    def inspect(self, source, module="order"):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / ("backend/app/features/" + module + "/api/routes.py")
            path.parent.mkdir(parents=True)
            path.write_text(source)
            return {issue.rule for issue in source_model_issues(root)}

    def test_explicit_route_metadata_and_owner(self):
        source = """from fastapi import APIRouter
router = APIRouter(prefix="/api/v1/order")
@router.get("/detail")
def detail():
    return {}
"""
        self.assertTrue({"API005", "API009"} <= self.inspect(source))
        self.assertIn("API003", self.inspect(source, module="inventory"))

    def test_websocket_path_policy(self):
        self.assertIn("API003", self.inspect('from fastapi import APIRouter\nrouter = APIRouter()\n@router.websocket("/api/v1/order/{id}")\ndef connection(): pass\n'))

    def test_business_request_model_inheritance(self):
        source = """from fastapi import APIRouter
from pydantic import BaseModel
router = APIRouter(prefix="/api/v1/order")
class OrderCreateRequest(BaseModel):
    quantity: int
@router.post("/create", operation_id="order_create", response_model=OrderCreateResponse)
def create(request: OrderCreateRequest): pass
"""
        self.assertIn("API007", self.inspect(source))

    def test_security_declared_scheme(self):
        contract = valid_contract()
        op = contract["paths"]["/api/v1/order/detail"]["get"]
        op["security"] = [{"bearerAuth": []}]
        self.assertIn("API017", {issue.rule for issue in security_issues(contract)})
        contract["components"]["securitySchemes"] = {"bearerAuth": {"type": "http", "scheme": "bearer"}}
        self.assertEqual(list(security_issues(contract)), [])

    def test_business_scalar_request_cannot_bypass_model(self):
        source = """from fastapi import APIRouter
router = APIRouter(prefix="/api/v1/order")
@router.get("/detail", operation_id="order_detail", response_model=OrderDetailResponse)
def detail(order_id: int): pass
"""
        self.assertIn("API007", self.inspect(source))
