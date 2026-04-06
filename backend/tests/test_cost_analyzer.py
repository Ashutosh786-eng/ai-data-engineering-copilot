"""Unit tests for the cost analyzer service."""

from app.services.cost_analyzer import (
    _estimate_current_costs,
    _generate_cost_recommendations,
    _get_tier_recommendations,
    analyze_costs,
)
from app.services.parser import parse_pipeline
from tests.conftest import (
    SAMPLE_ADF_PIPELINE,
    SAMPLE_ADF_PIPELINE_NO_PARAMS,
    SAMPLE_LOGIC_APP,
    SAMPLE_SYNAPSE_PIPELINE,
)


class TestAnalyzeCosts:
    def test_returns_required_keys(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        result = analyze_costs(parsed)
        assert "pipeline_type" in result
        assert "current_estimate" in result
        assert "optimized_estimate" in result
        assert "potential_savings_percent" in result
        assert "recommendations" in result
        assert "tier_advice" in result

    def test_adf_pipeline_costs(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        result = analyze_costs(parsed)
        assert result["pipeline_type"] == "adf"
        assert result["current_estimate"]["total_monthly"] >= 0

    def test_logic_app_costs(self):
        parsed = parse_pipeline(SAMPLE_LOGIC_APP)
        result = analyze_costs(parsed)
        assert result["pipeline_type"] == "logic_app"
        assert result["current_estimate"]["total_monthly"] >= 0

    def test_savings_percent_with_optimizations(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE_NO_PARAMS)
        opt_data = {
            "optimizations": [
                {"category": "incremental_loading", "impact": "high"},
            ]
        }
        result = analyze_costs(parsed, opt_data)
        assert result["potential_savings_percent"] > 0

    def test_no_savings_without_optimizations(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        result = analyze_costs(parsed, None)
        assert result["potential_savings_percent"] == 0


class TestEstimateCurrentCosts:
    def test_adf_breakdown_keys(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        costs = _estimate_current_costs(parsed, "adf")
        assert "orchestration" in costs["breakdown"]
        assert "data_movement" in costs["breakdown"]
        assert "data_flow" in costs["breakdown"]

    def test_logic_app_breakdown_keys(self):
        parsed = parse_pipeline(SAMPLE_LOGIC_APP)
        costs = _estimate_current_costs(parsed, "logic_app")
        assert "action_executions" in costs["breakdown"]
        assert "connector_calls" in costs["breakdown"]

    def test_costs_are_positive(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        costs = _estimate_current_costs(parsed, "adf")
        assert costs["total_monthly"] > 0

    def test_assumptions_included(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        costs = _estimate_current_costs(parsed, "adf")
        assert "assumptions" in costs
        assert "runs_per_day" in costs["assumptions"]


class TestGenerateCostRecommendations:
    def test_detects_full_table_copy(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE_NO_PARAMS)
        recs = _generate_cost_recommendations(parsed, "adf")
        incremental = [r for r in recs if "Incremental" in r["title"]]
        assert len(incremental) >= 1

    def test_diu_optimization(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        recs = _generate_cost_recommendations(parsed, "adf")
        diu = [r for r in recs if "DIU" in r["title"]]
        assert len(diu) >= 1

    def test_dataflow_optimization(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        recs = _generate_cost_recommendations(parsed, "adf")
        df = [r for r in recs if "DataFlow" in r["title"]]
        assert len(df) >= 1

    def test_logic_app_http_batching(self):
        # Create a logic app with many HTTP actions
        parsed = {
            "type": "logic_app",
            "actions": [{"name": f"Http{i}", "type": "Http"} for i in range(6)],
            "activity_count": 6,
        }
        recs = _generate_cost_recommendations(parsed, "logic_app")
        batch = [r for r in recs if "Batch" in r["title"]]
        assert len(batch) >= 1

    def test_recommendation_has_required_fields(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        recs = _generate_cost_recommendations(parsed, "adf")
        if recs:
            rec = recs[0]
            assert "title" in rec
            assert "impact" in rec
            assert "estimated_savings" in rec
            assert "description" in rec
            assert "activities_affected" in rec


class TestGetTierRecommendations:
    def test_adf_tier_advice(self):
        parsed = parse_pipeline(SAMPLE_ADF_PIPELINE)
        advice = _get_tier_recommendations(parsed, "adf")
        assert len(advice) >= 1

    def test_synapse_tier_advice(self):
        parsed = parse_pipeline(SAMPLE_SYNAPSE_PIPELINE)
        advice = _get_tier_recommendations(parsed, "synapse")
        assert len(advice) >= 1
        services = [a["service"] for a in advice]
        assert any("Synapse" in s for s in services)

    def test_logic_app_tier_advice(self):
        parsed = parse_pipeline(SAMPLE_LOGIC_APP)
        advice = _get_tier_recommendations(parsed, "logic_app")
        assert len(advice) >= 1
