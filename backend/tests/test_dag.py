"""Unit tests for the DAG construction service."""

from app.services.dag import _sanitize_id, build_dag
from app.services.parser import parse_pipeline
from tests.conftest import (
    SAMPLE_ADF_PIPELINE,
    SAMPLE_LOGIC_APP,
    SAMPLE_SYNAPSE_PIPELINE,
)


class TestBuildDAG:
    def test_returns_nodes_and_edges(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        dag = build_dag(parsed)
        assert "nodes" in dag
        assert "edges" in dag

    def test_correct_node_count(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        dag = build_dag(parsed)
        assert len(dag["nodes"]) == 3

    def test_correct_edge_count(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        dag = build_dag(parsed)
        # CopyFromSQL -> TransformData, TransformData -> LoadToWarehouse
        assert len(dag["edges"]) == 2

    def test_node_has_required_fields(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        dag = build_dag(parsed)
        node = dag["nodes"][0]
        assert "id" in node
        assert "label" in node
        assert "type" in node
        assert "metadata" in node

    def test_edge_has_required_fields(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        dag = build_dag(parsed)
        edge = dag["edges"][0]
        assert "source" in edge
        assert "target" in edge
        assert "label" in edge

    def test_node_color_assigned(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        dag = build_dag(parsed)
        for node in dag["nodes"]:
            assert "color" in node["metadata"]

    def test_synapse_pipeline_dag(self):
        parsed = parse_pipeline(SAMPLE_SYNAPSE_PIPELINE)
        dag = build_dag(parsed)
        assert len(dag["nodes"]) == 2
        assert len(dag["edges"]) == 1

    def test_logic_app_dag_includes_triggers(self):
        parsed = parse_pipeline(SAMPLE_LOGIC_APP)
        dag = build_dag(parsed)
        trigger_nodes = [n for n in dag["nodes"] if n["type"] == "Trigger"]
        assert len(trigger_nodes) == 1

    def test_logic_app_trigger_edges(self):
        parsed = parse_pipeline(SAMPLE_LOGIC_APP)
        dag = build_dag(parsed)
        # Trigger should connect to actions without explicit deps
        trigger_edges = [e for e in dag["edges"] if e["label"] == "triggers"]
        assert len(trigger_edges) >= 1


class TestSanitizeId:
    def test_spaces_replaced(self):
        assert _sanitize_id("My Activity") == "my_activity"

    def test_hyphens_replaced(self):
        assert _sanitize_id("my-activity") == "my_activity"

    def test_lowercase(self):
        assert _sanitize_id("MyActivity") == "myactivity"

    def test_combined(self):
        assert _sanitize_id("My Cool-Activity") == "my_cool_activity"
