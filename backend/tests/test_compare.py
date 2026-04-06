"""Unit tests for the pipeline comparison service."""

from app.services.compare import (
    _compare_dict,
    _generate_comparison_summary,
    _is_named_list,
    compare_pipelines,
)
from app.services.parser import parse_pipeline
from tests.conftest import SAMPLE_ADF_PIPELINE, SAMPLE_ADF_PIPELINE_NO_PARAMS


class TestComparePipelines:
    def test_returns_required_keys(self):
        parsed_a = parse_pipeline(SAMPLE_ADF_PIPELINE)
        parsed_b = parse_pipeline(SAMPLE_ADF_PIPELINE_NO_PARAMS)
        result = compare_pipelines(parsed_a, parsed_b)
        assert "pipeline_a" in result
        assert "pipeline_b" in result
        assert "differences" in result
        assert "summary" in result

    def test_identical_pipelines_no_diffs(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        result = compare_pipelines(parsed, parsed)
        assert len(result["differences"]) == 0

    def test_different_pipelines_have_diffs(self):
        parsed_a = parse_pipeline(SAMPLE_ADF_PIPELINE)
        parsed_b = parse_pipeline(SAMPLE_ADF_PIPELINE_NO_PARAMS)
        result = compare_pipelines(parsed_a, parsed_b)
        assert len(result["differences"]) > 0

    def test_names_in_result(self):
        parsed_a = parse_pipeline(SAMPLE_ADF_PIPELINE)
        parsed_b = parse_pipeline(SAMPLE_ADF_PIPELINE_NO_PARAMS)
        result = compare_pipelines(parsed_a, parsed_b)
        assert result["pipeline_a"] == "SampleADFPipeline"
        assert result["pipeline_b"] == "NoParamsPipeline"


class TestCompareDict:
    def test_detects_added_key(self):
        diffs = []
        _compare_dict({"a": 1}, {"a": 1, "b": 2}, "", diffs)
        added = [d for d in diffs if d["type"] == "added"]
        assert len(added) == 1
        assert added[0]["path"] == "b"

    def test_detects_removed_key(self):
        diffs = []
        _compare_dict({"a": 1, "b": 2}, {"a": 1}, "", diffs)
        removed = [d for d in diffs if d["type"] == "removed"]
        assert len(removed) == 1

    def test_detects_modified_value(self):
        diffs = []
        _compare_dict({"a": 1}, {"a": 2}, "", diffs)
        modified = [d for d in diffs if d["type"] == "modified"]
        assert len(modified) == 1
        assert modified[0]["old_value"] == 1
        assert modified[0]["new_value"] == 2

    def test_nested_dicts(self):
        diffs = []
        _compare_dict(
            {"a": {"x": 1}},
            {"a": {"x": 2}},
            "",
            diffs,
        )
        assert len(diffs) == 1
        assert diffs[0]["path"] == "a.x"

    def test_no_diffs_for_equal(self):
        diffs = []
        _compare_dict({"a": 1, "b": "hello"}, {"a": 1, "b": "hello"}, "", diffs)
        assert len(diffs) == 0


class TestIsNamedList:
    def test_named_list(self):
        assert _is_named_list([{"name": "a"}, {"name": "b"}]) is True

    def test_not_named_list(self):
        assert _is_named_list([1, 2, 3]) is False

    def test_mixed_list(self):
        assert _is_named_list([{"name": "a"}, {"no_name": "b"}]) is False

    def test_empty_list(self):
        assert _is_named_list([]) is True


class TestGenerateComparisonSummary:
    def test_no_differences(self):
        summary = _generate_comparison_summary(
            [], {"activity_count": 3}, {"activity_count": 3}
        )
        assert "no differences" in summary

    def test_with_differences(self):
        diffs = [
            {"type": "added"},
            {"type": "removed"},
            {"type": "modified"},
        ]
        summary = _generate_comparison_summary(
            diffs, {"activity_count": 3}, {"activity_count": 5}
        )
        assert "1 addition" in summary
        assert "1 removal" in summary
        assert "1 modification" in summary
        assert "changed from 3 to 5" in summary
