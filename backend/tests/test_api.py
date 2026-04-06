"""Integration tests for API endpoints."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app
from tests.conftest import SAMPLE_ADF_PIPELINE

client = TestClient(app)


def setup_module():
    """Create tables for testing."""
    Base.metadata.create_all(bind=engine)


def _create_pipeline():
    """Helper to create a pipeline for testing."""
    response = client.post(
        "/api/pipelines",
        json={
            "name": "TestPipeline",
            "pipeline_type": "adf",
            "raw_json": SAMPLE_ADF_PIPELINE,
        },
    )
    return response


class TestHealthCheck:
    def test_health_returns_200(self):
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestPipelineUpload:
    def test_upload_pipeline(self):
        response = _create_pipeline()
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "TestPipeline"
        assert data["pipeline_type"] == "adf"
        assert "id" in data

    def test_upload_returns_raw_json(self):
        response = _create_pipeline()
        data = response.json()
        assert "raw_json" in data


class TestPipelineList:
    def test_list_pipelines(self):
        _create_pipeline()
        response = client.get("/api/pipelines")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1


class TestPipelineGet:
    def test_get_pipeline(self):
        create_resp = _create_pipeline()
        pid = create_resp.json()["id"]
        response = client.get(f"/api/pipelines/{pid}")
        assert response.status_code == 200
        assert response.json()["id"] == pid

    def test_get_nonexistent_pipeline(self):
        response = client.get("/api/pipelines/nonexistent-id")
        assert response.status_code == 404


class TestPipelineDAG:
    def test_get_dag(self):
        create_resp = _create_pipeline()
        pid = create_resp.json()["id"]
        response = client.get(f"/api/pipelines/{pid}/dag")
        assert response.status_code == 200
        data = response.json()
        assert "nodes" in data
        assert "edges" in data
        assert len(data["nodes"]) == 3


class TestPipelineAnalysis:
    @patch("app.services.analyzer._get_ai_analysis", return_value=None)
    def test_analyze_pipeline(self, _mock_ai):
        create_resp = _create_pipeline()
        pid = create_resp.json()["id"]
        response = client.get(f"/api/pipelines/{pid}/analyze")
        assert response.status_code == 200
        data = response.json()
        assert "issues" in data
        assert "score" in data
        assert "summary" in data
        assert data["pipeline_id"] == pid


class TestPipelineOptimization:
    @patch("app.services.optimizer._get_ai_optimizations", return_value=None)
    @patch("app.services.analyzer._get_ai_analysis", return_value=None)
    def test_optimize_pipeline(self, _mock_ai1, _mock_ai2):
        create_resp = _create_pipeline()
        pid = create_resp.json()["id"]
        response = client.get(f"/api/pipelines/{pid}/optimize")
        assert response.status_code == 200
        data = response.json()
        assert "optimizations" in data
        assert "estimated_improvement" in data


class TestPipelineExport:
    def test_export_pipeline(self):
        create_resp = _create_pipeline()
        pid = create_resp.json()["id"]
        response = client.get(f"/api/pipelines/{pid}/export")
        assert response.status_code == 200
        data = response.json()
        assert "optimized_json" in data
        assert "changes_applied" in data


class TestPipelineCosts:
    def test_cost_analysis(self):
        create_resp = _create_pipeline()
        pid = create_resp.json()["id"]
        response = client.get(f"/api/pipelines/{pid}/costs")
        assert response.status_code == 200
        data = response.json()
        assert "current_estimate" in data
        assert "recommendations" in data
        assert "tier_advice" in data


class TestPipelineDebug:
    @patch("app.services.debugger._get_ai_debug_analysis", return_value="")
    def test_debug_pipeline(self, _mock_ai):
        create_resp = _create_pipeline()
        pid = create_resp.json()["id"]
        response = client.post(
            f"/api/pipelines/{pid}/debug",
            json={"error_message": "Connection refused by remote host"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["category"] == "connectivity"
        assert "root_cause" in data
        assert "fix_steps" in data


class TestPipelineDelete:
    def test_delete_pipeline(self):
        create_resp = _create_pipeline()
        pid = create_resp.json()["id"]
        response = client.delete(f"/api/pipelines/{pid}")
        assert response.status_code == 204

        get_resp = client.get(f"/api/pipelines/{pid}")
        assert get_resp.status_code == 404

    def test_delete_nonexistent(self):
        response = client.delete("/api/pipelines/nonexistent-id")
        assert response.status_code == 404
