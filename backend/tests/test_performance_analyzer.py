"""Unit tests for the query performance analyzer service."""

from unittest.mock import patch

from app.services.performance_analyzer import (
    _analyze_complexity,
    _calculate_performance_score,
    _detect_anti_patterns,
    _generate_summary,
    analyze_query_performance,
)


class TestDetectAntiPatterns:
    def test_detects_select_star(self):
        code = "SELECT * FROM customers WHERE id = 1"
        issues = _detect_anti_patterns(code, "sql")
        names = [i["name"] for i in issues]
        assert "SELECT * usage" in names

    def test_detects_leading_wildcard(self):
        code = "SELECT name FROM users WHERE name LIKE '%john'"
        issues = _detect_anti_patterns(code, "sql")
        names = [i["name"] for i in issues]
        assert "Leading wildcard in LIKE" in names

    def test_detects_cursor(self):
        code = "DECLARE CURSOR cur FOR SELECT id FROM orders"
        issues = _detect_anti_patterns(code, "sql")
        names = [i["name"] for i in issues]
        assert "Cursor usage" in names

    def test_detects_cross_join(self):
        code = "SELECT a.id FROM tableA a CROSS JOIN tableB b"
        issues = _detect_anti_patterns(code, "sql")
        names = [i["name"] for i in issues]
        assert "Cross join / Cartesian product" in names

    def test_detects_not_in_subquery(self):
        code = "SELECT id FROM orders WHERE customer_id NOT IN (SELECT id FROM blacklist)"
        issues = _detect_anti_patterns(code, "sql")
        names = [i["name"] for i in issues]
        assert "NOT IN with subquery" in names

    def test_detects_collect(self):
        code = "df.collect()"
        issues = _detect_anti_patterns(code, "pyspark")
        names = [i["name"] for i in issues]
        assert "collect() on large DataFrame" in names

    def test_detects_topandas(self):
        code = "pdf = df.toPandas()"
        issues = _detect_anti_patterns(code, "pyspark")
        names = [i["name"] for i in issues]
        assert "toPandas() conversion" in names

    def test_detects_repartition_to_one(self):
        code = "df.repartition(1).write.csv('output')"
        issues = _detect_anti_patterns(code, "pyspark")
        names = [i["name"] for i in issues]
        assert "Repartition to 1 partition" in names

    def test_detects_python_udf(self):
        code = "my_udf = udf(lambda x: x.upper(), StringType())"
        issues = _detect_anti_patterns(code, "pyspark")
        names = [i["name"] for i in issues]
        assert "Python UDF usage" in names

    def test_no_issues_clean_sql(self):
        code = "SELECT id, name FROM customers WHERE status = 'active'"
        issues = _detect_anti_patterns(code, "sql")
        assert len(issues) == 0

    def test_issue_has_required_fields(self):
        code = "SELECT * FROM t"
        issues = _detect_anti_patterns(code, "sql")
        issue = issues[0]
        assert "name" in issue
        assert "severity" in issue
        assert "description" in issue
        assert "recommendation" in issue
        assert "impact" in issue
        assert "occurrences" in issue
        assert "locations" in issue

    def test_location_has_line_number(self):
        code = "SELECT * FROM t"
        issues = _detect_anti_patterns(code, "sql")
        loc = issues[0]["locations"][0]
        assert "line" in loc
        assert "snippet" in loc


class TestAnalyzeComplexity:
    def test_sql_low_complexity(self):
        code = "SELECT id FROM users WHERE active = 1"
        metrics = _analyze_complexity(code, "sql")
        assert metrics["complexity"] == "low"
        assert metrics["join_count"] == 0

    def test_sql_medium_complexity(self):
        code = """
        SELECT a.id, b.name
        FROM orders a
        JOIN customers b ON a.customer_id = b.id
        JOIN products c ON a.product_id = c.id
        JOIN categories d ON c.category_id = d.id
        WHERE a.status = 'active'
        """
        metrics = _analyze_complexity(code, "sql")
        assert metrics["complexity"] == "medium"
        assert metrics["join_count"] == 3

    def test_sql_high_complexity(self):
        code = """
        SELECT a.id FROM t1 a
        JOIN t2 b ON a.id = b.id
        JOIN t3 c ON b.id = c.id
        JOIN t4 d ON c.id = d.id
        JOIN t5 e ON d.id = e.id
        JOIN t6 f ON e.id = f.id
        JOIN t7 g ON f.id = g.id
        """
        metrics = _analyze_complexity(code, "sql")
        assert metrics["complexity"] == "high"

    def test_sql_counts_subqueries(self):
        code = "SELECT id FROM (SELECT id FROM users) sub"
        metrics = _analyze_complexity(code, "sql")
        assert metrics["subquery_count"] >= 1

    def test_pyspark_low_complexity(self):
        code = "df = spark.read.parquet('data')\ndf.show()"
        metrics = _analyze_complexity(code, "pyspark")
        assert metrics["complexity"] == "low"

    def test_pyspark_counts_shuffles(self):
        code = """
        df.groupBy('category').agg(sum('amount'))
        .join(other_df, 'id')
        .repartition(10)
        """
        metrics = _analyze_complexity(code, "pyspark")
        assert metrics["shuffle_operations"] >= 2


class TestCalculatePerformanceScore:
    def test_perfect_score(self):
        score = _calculate_performance_score([], {"complexity": "low"})
        assert score == 100

    def test_critical_penalty(self):
        issues = [{"severity": "critical", "occurrences": 1}]
        score = _calculate_performance_score(issues, {"complexity": "low"})
        assert score == 80

    def test_multiple_occurrences_capped(self):
        issues = [{"severity": "warning", "occurrences": 10}]
        score = _calculate_performance_score(issues, {"complexity": "low"})
        # Capped at 3 occurrences: 100 - (10 * 3) = 70
        assert score == 70

    def test_high_complexity_penalty(self):
        score = _calculate_performance_score([], {"complexity": "high"})
        assert score == 90

    def test_score_floor_at_zero(self):
        issues = [{"severity": "critical", "occurrences": 3}] * 5
        score = _calculate_performance_score(issues, {"complexity": "high"})
        assert score == 0


class TestGenerateSummary:
    def test_no_issues(self):
        summary = _generate_summary([], 100, "sql")
        assert "No performance issues" in summary
        assert "SQL" in summary

    def test_with_issues(self):
        issues = [
            {"severity": "critical"},
            {"severity": "warning"},
        ]
        summary = _generate_summary(issues, 60, "pyspark")
        assert "1 critical" in summary
        assert "1 warning" in summary
        assert "PySpark" in summary


class TestAnalyzeQueryPerformance:
    @patch("app.services.performance_analyzer._get_ai_performance_suggestions", return_value="")
    def test_returns_required_keys(self, _mock_ai):
        result = analyze_query_performance("SELECT * FROM t", "sql")
        assert "language" in result
        assert "issues" in result
        assert "metrics" in result
        assert "score" in result
        assert "summary" in result

    @patch("app.services.performance_analyzer._get_ai_performance_suggestions", return_value="")
    def test_detects_sql_issues(self, _mock_ai):
        result = analyze_query_performance("SELECT * FROM users", "sql")
        assert len(result["issues"]) >= 1

    @patch("app.services.performance_analyzer._get_ai_performance_suggestions", return_value="")
    def test_pyspark_analysis(self, _mock_ai):
        code = "df.collect()\ndf.toPandas()"
        result = analyze_query_performance(code, "pyspark")
        assert len(result["issues"]) >= 2
        assert result["language"] == "pyspark"
