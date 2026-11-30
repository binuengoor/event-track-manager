"""API docs (/docs, /redoc, /openapi.json) are hidden unless ENABLE_API_DOCS is on."""
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app


@pytest.mark.skipif(settings.enable_api_docs, reason="ENABLE_API_DOCS is on in this environment")
def test_api_docs_return_404_when_disabled():
    client = TestClient(app)
    assert client.get("/docs").status_code == 404
    assert client.get("/redoc").status_code == 404
    assert client.get("/openapi.json").status_code == 404
