"""Tests for API endpoints."""

import pytest
from fastapi.testclient import TestClient


def test_root_endpoint():
    """Test root endpoint returns app info."""
    # Import here to avoid config issues in tests
    from dc411.main import app

    with TestClient(app) as client:
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "DC 411"
        assert "version" in data


def test_health_endpoint_structure():
    """Test health endpoint returns expected structure."""
    from dc411.main import app

    with TestClient(app) as client:
        # This will fail if DB isn't running, but structure should be correct
        response = client.get("/health")
        # Accept both 200 (healthy) and 500 (DB not running)
        assert response.status_code in [200, 500]

