import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


def test_app_starts():
    assert app is not None


def test_openapi_endpoint(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "openapi" in response.json()


def test_docs_endpoint(client):
    response = client.get("/docs")
    assert response.status_code == 200


def test_redoc_endpoint(client):
    response = client.get("/redoc")
    assert response.status_code == 200


def test_health_endpoint_if_available(client):
    response = client.get("/health")

    if response.status_code == 404:
        pytest.skip("No /health endpoint registered")

    assert response.status_code == 200


def test_root_endpoint_if_available(client):
    response = client.get("/")

    if response.status_code == 404:
        pytest.skip("No root endpoint registered")

    assert response.status_code == 200
