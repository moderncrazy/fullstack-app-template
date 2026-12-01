"""Response validation uses explicitly executed fixture HTTP calls only."""
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Annotated

from fastapi import File, UploadFile, Query
from fastapi.responses import Response, StreamingResponse, JSONResponse
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.core.config import Settings
from app.main import create_app
from app.infrastructure.responses import REQUEST_ID, error_declaration
from app.infrastructure.errors.definitions import VALIDATION_ERROR, INTERNAL_ERROR
from app.infrastructure.schemas.requests import RequestQuery
from app.infrastructure.schemas.responses import SuccessResponse, success_response
from pydantic import BaseModel

from scripts.api.response_validation import response_issues


class FixtureQuery(RequestQuery):
    count: int


class FixtureData(BaseModel):
    count: int


class FixtureResponse(SuccessResponse[FixtureData]):
    pass


def fixture_app(directory):
    app = create_app(Settings.load(environ={"TELEMETRY_ENABLED": "false", "LOG_DIRECTORY": directory}))
    common = {200: {"headers": REQUEST_ID}, 422: error_declaration(VALIDATION_ERROR), 500: error_declaration(INTERNAL_ERROR)}

    @app.get("/fixture/query", operation_id="fixture_query", response_model=FixtureResponse, responses=common)
    def query(request: Annotated[FixtureQuery, Query()]):
        return success_response(FixtureResponse, FixtureData(count=request.count))

    @app.post("/fixture/upload", operation_id="fixture_upload", response_model=FixtureResponse, responses=common)
    async def upload(file: Annotated[UploadFile, File()]):
        content = await file.read()
        await file.close()
        return success_response(FixtureResponse, FixtureData(count=len(content)))

    @app.post("/fixture/task", operation_id="fixture_task", status_code=202, response_model=FixtureResponse,
              responses={202: {"headers": REQUEST_ID}, 500: error_declaration(INTERNAL_ERROR)})
    def task():
        return success_response(FixtureResponse, FixtureData(count=1))

    @app.get("/fixture/download", operation_id="fixture_download", response_class=Response, response_model=None,
             responses={200: {"headers": {**REQUEST_ID, "Content-Disposition": {"schema": {"type": "string"}}},
                              "content": {"application/octet-stream": {"schema": {"type": "string", "format": "binary"}}}}})
    def download():
        return Response(b"fixture", media_type="application/octet-stream", headers={"Content-Disposition": "attachment; filename=fixture.bin"})

    @app.get("/fixture/events", operation_id="fixture_events", response_class=StreamingResponse, response_model=None,
             responses={200: {"headers": {**REQUEST_ID, "Cache-Control": {"schema": {"type": "string"}}},
                              "content": {"text/event-stream": {"schema": {"type": "string"}}}}})
    def events():
        return StreamingResponse(iter(["event: progress\ndata: {\"count\":1}\n\n"]), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})

    @app.get("/fixture/bad", operation_id="fixture_bad", response_model=FixtureResponse, responses=common)
    def bad():
        return JSONResponse({"code": 0, "data": {"count": "wrong"}, "error": None, "message": "success"})

    return app


class RuntimeResponseTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.app = fixture_app(folder.name)
        self.document = self.app.openapi()

    def check(self, path, method, response):
        self.assertEqual(list(response_issues(self.document, path, method, response)), [])

    def test_query_and_validation_envelope(self):
        with TestClient(self.app) as client:
            self.check("/fixture/query", "get", client.get("/fixture/query?count=5"))
            invalid = client.get("/fixture/query?count=5&unknown=1")
            self.assertEqual(invalid.status_code, 422)
            self.check("/fixture/query", "get", invalid)

    def test_upload_download_accepted_and_event_stream(self):
        with TestClient(self.app) as client:
            uploaded = client.post("/fixture/upload", files={"file": ("fixture.bin", b"fixture", "application/octet-stream")})
            self.assertEqual(uploaded.json()["data"]["count"], 7)
            self.check("/fixture/upload", "post", uploaded)
            task = client.post("/fixture/task")
            self.assertEqual(task.status_code, 202)
            self.check("/fixture/task", "post", task)
            download = client.get("/fixture/download")
            self.assertEqual(download.content, b"fixture")
            self.check("/fixture/download", "get", download)
            with client.stream("GET", "/fixture/events") as response:
                self.check("/fixture/events", "get", response)
                self.assertIn("event: progress", "".join(response.iter_text()))

    def test_runtime_schema_drift_despite_matching_openapi(self):
        with TestClient(self.app) as client:
            response = client.get("/fixture/bad")
            self.assertEqual(response.status_code, 200)
            self.assertTrue(any("count" in item.message for item in response_issues(
                self.document, "/fixture/bad", "get", response)))

    def test_undeclared_status_and_wrong_error_identity(self):
        from httpx import Response as HttpResponse
        wrong = HttpResponse(418, json={"code": 100009, "data": None, "error": {"type": "INTERNAL_ERROR", "fields": None}, "message": "failure"})
        self.assertTrue(list(response_issues(self.document, "/fixture/query", "get", wrong)))
        wrong = HttpResponse(422, headers={"x-request-id": "fixture"}, json={"code": 100009, "data": None, "error": {"type": "INTERNAL_ERROR", "fields": None}, "message": "failure"})
        self.assertTrue(any("error" in issue.message for issue in response_issues(self.document, "/fixture/query", "get", wrong)))
