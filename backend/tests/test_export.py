"""Unit tests for the pipeline export service."""

from app.services.export import export_optimized_pipeline


class TestExportOptimizedPipeline:
    def test_returns_required_keys(self):
        raw = {"properties": {"activities": []}}
        result = export_optimized_pipeline(raw, {})
        assert "pipeline_id" in result
        assert "optimized_json" in result
        assert "changes_applied" in result

    def test_adds_retry_policy(self):
        raw = {
            "properties": {
                "activities": [
                    {"name": "CopyData", "type": "Copy", "typeProperties": {}},
                ]
            }
        }
        result = export_optimized_pipeline(raw, {})
        activity = result["optimized_json"]["properties"]["activities"][0]
        assert activity["policy"]["retry"] == 3
        assert any("retry" in c.lower() for c in result["changes_applied"])

    def test_adds_timeout(self):
        raw = {
            "properties": {
                "activities": [
                    {"name": "CopyData", "type": "Copy", "policy": {"retry": 2}},
                ]
            }
        }
        result = export_optimized_pipeline(raw, {})
        activity = result["optimized_json"]["properties"]["activities"][0]
        assert activity["policy"]["timeout"] == "01:00:00"

    def test_preserves_existing_retry(self):
        raw = {
            "properties": {
                "activities": [
                    {"name": "CopyData", "type": "Copy", "policy": {"retry": 5, "timeout": "02:00:00"}},
                ]
            }
        }
        result = export_optimized_pipeline(raw, {})
        activity = result["optimized_json"]["properties"]["activities"][0]
        assert activity["policy"]["retry"] == 5
        assert activity["policy"]["timeout"] == "02:00:00"

    def test_adds_parameters_section(self):
        raw = {"properties": {"activities": []}}
        result = export_optimized_pipeline(raw, {})
        assert "parameters" in result["optimized_json"]["properties"]

    def test_adds_optimization_annotation(self):
        raw = {"properties": {"activities": [], "annotations": []}}
        result = export_optimized_pipeline(raw, {})
        annotations = result["optimized_json"]["properties"]["annotations"]
        assert "optimized-by-copilot" in annotations

    def test_does_not_mutate_original(self):
        raw = {
            "properties": {
                "activities": [
                    {"name": "A", "type": "Copy"},
                ]
            }
        }
        export_optimized_pipeline(raw, {})
        # Original should not have been modified
        assert "policy" not in raw["properties"]["activities"][0]
