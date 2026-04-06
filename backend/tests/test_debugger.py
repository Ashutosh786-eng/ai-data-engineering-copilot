"""Unit tests for the pipeline debugger service."""

from unittest.mock import patch

from app.services.debugger import (
    _analyze_failing_activity,
    _build_debug_report,
    _match_error_patterns,
    debug_pipeline_error,
)


class TestMatchErrorPatterns:
    def test_matches_timeout(self):
        matches = _match_error_patterns("The activity timed out after 7 days")
        assert len(matches) >= 1
        assert matches[0]["category"] == "timeout"

    def test_matches_connection_failure(self):
        matches = _match_error_patterns("Connection refused by remote host")
        assert len(matches) >= 1
        assert matches[0]["category"] == "connectivity"

    def test_matches_authentication_error(self):
        matches = _match_error_patterns("401 Unauthorized: access denied")
        assert len(matches) >= 1
        assert matches[0]["category"] == "authentication"

    def test_matches_oom(self):
        matches = _match_error_patterns("Java heap space: out of memory error")
        assert len(matches) >= 1
        assert matches[0]["category"] == "memory"

    def test_matches_deadlock(self):
        matches = _match_error_patterns("Transaction was deadlocked on resources")
        assert len(matches) >= 1
        assert matches[0]["category"] == "concurrency"

    def test_matches_schema_mismatch(self):
        matches = _match_error_patterns("Schema mismatch: column not found 'customer_id'")
        assert len(matches) >= 1
        assert matches[0]["category"] == "schema"

    def test_matches_data_type_error(self):
        matches = _match_error_patterns("Data type conversion failed for column 'amount'")
        assert len(matches) >= 1
        assert matches[0]["category"] == "data_type"

    def test_matches_throttling(self):
        matches = _match_error_patterns("429 Too Many Requests: rate limit exceeded")
        assert len(matches) >= 1
        assert matches[0]["category"] == "throttling"

    def test_no_match_returns_empty(self):
        matches = _match_error_patterns("Something completely unexpected happened")
        assert len(matches) == 0

    def test_match_has_required_fields(self):
        matches = _match_error_patterns("Connection refused")
        match = matches[0]
        assert "category" in match
        assert "title" in match
        assert "root_cause" in match
        assert "fix_steps" in match
        assert "prevention" in match
        assert "confidence" in match


class TestAnalyzeFailingActivity:
    def test_returns_empty_without_pipeline_data(self):
        issues = _analyze_failing_activity("error", None, None)
        assert issues == []

    def test_detects_missing_retry_policy(self):
        pipeline_data = {
            "activities": [
                {"name": "CopyData", "type": "Copy", "policy": {}, "type_properties": {}},
            ]
        }
        issues = _analyze_failing_activity("error", pipeline_data, "CopyData")
        retry_issues = [i for i in issues if "retry" in i["issue"].lower()]
        assert len(retry_issues) >= 1

    def test_detects_missing_timeout(self):
        pipeline_data = {
            "activities": [
                {"name": "CopyData", "type": "Copy", "policy": {"retry": 3}, "type_properties": {}},
            ]
        }
        issues = _analyze_failing_activity("error", pipeline_data, "CopyData")
        timeout_issues = [i for i in issues if "timeout" in i["issue"].lower()]
        assert len(timeout_issues) >= 1

    def test_detects_full_table_copy(self):
        pipeline_data = {
            "activities": [
                {
                    "name": "CopyData",
                    "type": "Copy",
                    "policy": {"retry": 3, "timeout": "01:00:00"},
                    "type_properties": {"source": {"type": "SqlSource"}},
                },
            ]
        }
        issues = _analyze_failing_activity("error", pipeline_data, "CopyData")
        copy_issues = [i for i in issues if "full table" in i["issue"].lower()]
        assert len(copy_issues) >= 1

    def test_finds_activity_by_name_in_error(self):
        pipeline_data = {
            "activities": [
                {"name": "LoadCustomers", "type": "Copy", "policy": {}, "type_properties": {}},
            ]
        }
        issues = _analyze_failing_activity(
            "LoadCustomers failed with error", pipeline_data, None
        )
        assert len(issues) >= 1


class TestBuildDebugReport:
    def test_with_matched_patterns(self):
        patterns = [
            {
                "category": "timeout",
                "title": "Activity Timeout",
                "root_cause": "Timed out",
                "fix_steps": ["Increase timeout"],
                "prevention": ["Monitor"],
                "confidence": "high",
            }
        ]
        report = _build_debug_report("timed out", patterns, [], "")
        assert report["category"] == "timeout"
        assert report["confidence"] == "high"
        assert report["root_cause"] == "Timed out"

    def test_without_matched_patterns(self):
        report = _build_debug_report("unknown error", [], [], "")
        assert report["category"] == "unknown"
        assert report["confidence"] == "low"

    def test_report_has_required_fields(self):
        report = _build_debug_report("error", [], [], "")
        assert "error_message" in report
        assert "category" in report
        assert "confidence" in report
        assert "root_cause" in report
        assert "fix_steps" in report
        assert "prevention" in report
        assert "matched_patterns" in report
        assert "activity_issues" in report
        assert "ai_analysis" in report


class TestDebugPipelineError:
    @patch("app.services.debugger._get_ai_debug_analysis", return_value="AI analysis")
    def test_returns_debug_report(self, _mock_ai):
        result = debug_pipeline_error("Connection refused")
        assert result["category"] == "connectivity"
        assert result["confidence"] == "high"

    @patch("app.services.debugger._get_ai_debug_analysis", return_value="")
    def test_unknown_error(self, _mock_ai):
        result = debug_pipeline_error("xyz random failure")
        assert result["category"] == "unknown"
