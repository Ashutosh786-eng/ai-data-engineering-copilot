"""Unit tests for the pipeline parser service."""

from app.services.parser import (
    detect_pipeline_type,
    parse_adf_pipeline,
    parse_logic_app,
    parse_pipeline,
    parse_synapse_pipeline,
)
from tests.conftest import (
    SAMPLE_ADF_PIPELINE,
    SAMPLE_LOGIC_APP,
    SAMPLE_SYNAPSE_PIPELINE,
)


class TestDetectPipelineType:
    def test_detect_adf_pipeline(self):
        assert detect_pipeline_type(SAMPLE_ADF_PIPELINE) == "adf"

    def test_detect_synapse_pipeline(self):
        assert detect_pipeline_type(SAMPLE_SYNAPSE_PIPELINE) == "synapse"

    def test_detect_logic_app(self):
        assert detect_pipeline_type(SAMPLE_LOGIC_APP) == "logic_app"

    def test_detect_adf_flat_structure(self):
        data = {"activities": [{"name": "A", "type": "Copy"}]}
        assert detect_pipeline_type(data) == "adf"

    def test_detect_logic_app_flat_structure(self):
        data = {"definition": {"triggers": {}, "actions": {}}}
        assert detect_pipeline_type(data) == "logic_app"

    def test_detect_defaults_to_adf(self):
        assert detect_pipeline_type({}) == "adf"


class TestParseADFPipeline:
    def test_parses_name(self):
        result = parse_adf_pipeline(SAMPLE_ADF_PIPELINE)
        assert result["name"] == "SampleADFPipeline"

    def test_parses_type(self):
        result = parse_adf_pipeline(SAMPLE_ADF_PIPELINE)
        assert result["type"] == "adf"

    def test_parses_activities(self):
        result = parse_adf_pipeline(SAMPLE_ADF_PIPELINE)
        assert result["activity_count"] == 3
        assert len(result["activities"]) == 3

    def test_parses_activity_details(self):
        result = parse_adf_pipeline(SAMPLE_ADF_PIPELINE)
        copy_activity = result["activities"][0]
        assert copy_activity["name"] == "CopyFromSQL"
        assert copy_activity["type"] == "Copy"
        assert copy_activity["inputs"] == ["SqlSource"]
        assert copy_activity["outputs"] == ["BlobSink"]

    def test_parses_dependencies(self):
        result = parse_adf_pipeline(SAMPLE_ADF_PIPELINE)
        transform = result["activities"][1]
        assert len(transform["depends_on"]) == 1
        assert transform["depends_on"][0]["activity"] == "CopyFromSQL"

    def test_parses_parameters(self):
        result = parse_adf_pipeline(SAMPLE_ADF_PIPELINE)
        assert "env" in result["parameters"]

    def test_handles_flat_structure(self):
        data = {"activities": [{"name": "A", "type": "Copy"}]}
        result = parse_adf_pipeline(data)
        assert result["activity_count"] == 1


class TestParseSynapsePipeline:
    def test_parses_name(self):
        result = parse_synapse_pipeline(SAMPLE_SYNAPSE_PIPELINE)
        assert result["name"] == "SynapsePipeline"

    def test_parses_type(self):
        result = parse_synapse_pipeline(SAMPLE_SYNAPSE_PIPELINE)
        assert result["type"] == "synapse"

    def test_parses_stored_procedure(self):
        result = parse_synapse_pipeline(SAMPLE_SYNAPSE_PIPELINE)
        sp_activity = result["activities"][0]
        assert sp_activity["stored_procedure"] == "usp_LoadData"

    def test_parses_notebook(self):
        result = parse_synapse_pipeline(SAMPLE_SYNAPSE_PIPELINE)
        nb_activity = result["activities"][1]
        assert nb_activity["notebook"] == "ETL_Notebook"

    def test_parses_linked_service(self):
        result = parse_synapse_pipeline(SAMPLE_SYNAPSE_PIPELINE)
        assert result["activities"][0]["linked_service"] == "SynapsePool"


class TestParseLogicApp:
    def test_parses_name(self):
        result = parse_logic_app(SAMPLE_LOGIC_APP)
        assert result["name"] == "SampleLogicApp"

    def test_parses_type(self):
        result = parse_logic_app(SAMPLE_LOGIC_APP)
        assert result["type"] == "logic_app"

    def test_parses_triggers(self):
        result = parse_logic_app(SAMPLE_LOGIC_APP)
        assert len(result["triggers"]) == 1
        assert result["triggers"][0]["name"] == "manual"

    def test_parses_actions(self):
        result = parse_logic_app(SAMPLE_LOGIC_APP)
        assert len(result["actions"]) == 3

    def test_parses_run_after_dependencies(self):
        result = parse_logic_app(SAMPLE_LOGIC_APP)
        process_action = next(a for a in result["actions"] if a["name"] == "ProcessData")
        assert len(process_action["depends_on"]) == 1
        assert process_action["depends_on"][0]["activity"] == "GetData"

    def test_activity_count_includes_triggers(self):
        result = parse_logic_app(SAMPLE_LOGIC_APP)
        assert result["activity_count"] == 4  # 1 trigger + 3 actions


class TestParsePipeline:
    def test_auto_detects_adf(self):
        result = parse_pipeline(SAMPLE_ADF_PIPELINE)
        assert result["type"] == "adf"

    def test_auto_detects_synapse(self):
        result = parse_pipeline(SAMPLE_SYNAPSE_PIPELINE)
        assert result["type"] == "synapse"

    def test_auto_detects_logic_app(self):
        result = parse_pipeline(SAMPLE_LOGIC_APP)
        assert result["type"] == "logic_app"

    def test_explicit_type_override(self):
        result = parse_pipeline(SAMPLE_ADF_PIPELINE, pipeline_type="adf")
        assert result["type"] == "adf"

    def test_unknown_type_defaults_to_adf(self):
        result = parse_pipeline(SAMPLE_ADF_PIPELINE, pipeline_type="unknown_type")
        assert result["type"] == "adf"
