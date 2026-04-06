"""Unit tests for the pipeline analyzer service."""

from unittest.mock import patch

from app.services.analyzer import (
    _calculate_health_score,
    _check_common_issues,
    _find_longest_chain,
    _generate_summary,
    analyze_pipeline,
)
from app.services.parser import parse_pipeline
from tests.conftest import SAMPLE_ADF_PIPELINE, SAMPLE_ADF_PIPELINE_NO_PARAMS


class TestAnalyzePipeline:
    @patch("app.services.analyzer._get_ai_analysis", return_value=None)
    def test_returns_required_keys(self, _mock_ai):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        result = analyze_pipeline(parsed)
        assert "issues" in result
        assert "summary" in result
        assert "score" in result

    @patch("app.services.analyzer._get_ai_analysis", return_value=None)
    def test_detects_missing_retry_policy(self, _mock_ai):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        result = analyze_pipeline(parsed)
        reliability_issues = [
            i for i in result["issues"] if i["category"] == "reliability"
        ]
        # TransformData and LoadToWarehouse have empty policies
        assert len(reliability_issues) >= 2

    @patch("app.services.analyzer._get_ai_analysis", return_value=None)
    def test_detects_full_table_copy(self, _mock_ai):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE_NO_PARAMS)
        result = analyze_pipeline(parsed)
        costly_issues = [
            i for i in result["issues"] if i["category"] == "costly_operation"
        ]
        assert len(costly_issues) >= 1

    @patch("app.services.analyzer._get_ai_analysis", return_value=None)
    def test_score_is_within_range(self, _mock_ai):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        result = analyze_pipeline(parsed)
        assert 0 <= result["score"] <= 100


class TestCalculateHealthScore:
    def test_perfect_score_no_issues(self):
        assert _calculate_health_score([]) == 100

    def test_critical_issue_penalty(self):
        issues = [{"severity": "critical"}]
        assert _calculate_health_score(issues) == 80

    def test_warning_penalty(self):
        issues = [{"severity": "warning"}]
        assert _calculate_health_score(issues) == 90

    def test_info_penalty(self):
        issues = [{"severity": "info"}]
        assert _calculate_health_score(issues) == 97

    def test_score_floor_at_zero(self):
        issues = [{"severity": "critical"}] * 10
        assert _calculate_health_score(issues) == 0

    def test_mixed_severities(self):
        issues = [
            {"severity": "critical"},
            {"severity": "warning"},
            {"severity": "info"},
        ]
        score = _calculate_health_score(issues)
        assert score == 67  # 100 - 20 - 10 - 3


class TestGenerateSummary:
    def test_no_issues(self):
        summary = _generate_summary([], 100)
        assert "no issues" in summary
        assert "Excellent" in summary

    def test_critical_issues(self):
        issues = [{"severity": "critical"}, {"severity": "critical"}]
        summary = _generate_summary(issues, 60)
        assert "2 critical" in summary

    def test_grade_good(self):
        summary = _generate_summary([], 75)
        assert "Good" in summary

    def test_grade_fair(self):
        summary = _generate_summary([], 55)
        assert "Fair" in summary

    def test_grade_needs_improvement(self):
        summary = _generate_summary([], 30)
        assert "Needs Improvement" in summary


class TestFindLongestChain:
    def test_empty_activities(self):
        assert _find_longest_chain([]) == 0

    def test_single_activity(self):
        activities = [{"name": "A", "depends_on": []}]
        assert _find_longest_chain(activities) == 1

    def test_linear_chain(self):
        activities = [
            {"name": "A", "depends_on": []},
            {"name": "B", "depends_on": [{"activity": "A"}]},
            {"name": "C", "depends_on": [{"activity": "B"}]},
        ]
        assert _find_longest_chain(activities) == 3


class TestCheckCommonIssues:
    def test_detects_no_parameters(self):
        parsed = {"activity_count": 5, "parameters": {}}
        issues = _check_common_issues(parsed)
        param_issues = [i for i in issues if "parameters" in i["message"].lower()]
        assert len(param_issues) == 1

    def test_detects_too_many_activities(self):
        parsed = {"activity_count": 25, "parameters": {"p": "v"}}
        issues = _check_common_issues(parsed)
        maintainability = [i for i in issues if i["category"] == "maintainability"]
        assert len(maintainability) >= 1
