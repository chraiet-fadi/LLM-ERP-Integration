"""Business recommendation engine tests."""
from __future__ import annotations

import pytest

from src.business_intelligence import BusinessIntelligence
from src.recommendations import generate_recommendations, recommendations_to_dataframe

REQUIRED_FIELDS = ("id", "module", "severity", "title", "issue", "evidence", "impact", "action", "supporting_data", "confidence")
TEXT_FIELDS = ("title", "issue", "evidence", "impact", "action")


def test_validation_recommendations_are_complete(validation_bi):
    recommendations = generate_recommendations(validation_bi, limit=12)
    assert len(recommendations) >= 6
    for rec in recommendations:
        for field in REQUIRED_FIELDS:
            assert field in rec, f"Missing field {field}"
        for field in TEXT_FIELDS:
            assert isinstance(rec[field], str) and len(rec[field]) > 15, f"{field} too short: {rec[field]!r}"
        assert rec["severity"] in {"Critical", "High", "Medium", "Low"}
        assert rec["module"] in {"Sales", "Inventory", "Finance", "HR", "Procurement"}
        assert rec["supporting_data"]
        assert rec["confidence"] in {"High", "Medium"}

    ids = {rec["id"] for rec in recommendations}
    assert {
        "restock-2", "restock-1", "overdue-receivables", "delayed-purchase-orders",
        "net-margin", "supplier-concentration", "attendance", "open-roles",
    } <= ids


def test_restock_recommendations_are_data_backed(validation_bi):
    by_id = {rec["id"]: rec for rec in generate_recommendations(validation_bi, limit=12)}
    product_b = by_id["restock-2"]
    assert product_b["severity"] == "Critical"
    assert product_b["module"] == "Inventory"
    assert "out of stock" in product_b["issue"]
    assert "0 units" in product_b["evidence"]
    assert product_b["supporting_data"]["suggested_order_qty"] == 10
    assert product_b["supporting_data"]["estimated_cost"] == 500.0
    assert "Supplier Two" in product_b["action"]
    assert "exposed to stockout" in product_b["impact"]

    product_a = by_id["restock-1"]
    assert product_a["severity"] == "High"
    assert "below its reorder level" in product_a["issue"]
    assert product_a["supporting_data"]["suggested_order_qty"] == 15
    assert product_a["supporting_data"]["estimated_cost"] == 150.0


def test_finance_procurement_and_hr_recommendations(validation_bi):
    by_id = {rec["id"]: rec for rec in generate_recommendations(validation_bi, limit=12)}

    overdue = by_id["overdue-receivables"]
    assert overdue["module"] == "Finance"
    assert overdue["supporting_data"]["overdue_amount"] == 300.0
    assert "$300" in overdue["issue"]
    assert "INV-2025-0002" in overdue["evidence"]

    delayed = by_id["delayed-purchase-orders"]
    assert delayed["module"] == "Procurement"
    assert delayed["supporting_data"]["delayed_orders"] == 1
    assert delayed["supporting_data"]["longest_po"] == "PO-2025-0002"
    assert "$450" in delayed["issue"]

    margin = by_id["net-margin"]
    assert margin["supporting_data"]["net_margin_pct"] == 4.88
    assert "4.9%" in margin["issue"]

    attendance = by_id["attendance"]
    assert "Finance" in attendance["evidence"]
    assert attendance["supporting_data"]["company_rate_pct"] == 75.0

    concentration = by_id["supplier-concentration"]
    assert concentration["supporting_data"]["spend_share_pct"] == pytest.approx(61.64, abs=0.01)
    assert "Supplier Two" in concentration["issue"]


def test_recommendation_limit_and_severity_sorting(validation_bi):
    recommendations = generate_recommendations(validation_bi, limit=3)
    assert len(recommendations) == 3
    order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    ranks = [order[rec["severity"]] for rec in recommendations]
    assert ranks == sorted(ranks)
    assert recommendations[0]["id"] == "restock-2"
    assert recommendations[1]["id"] == "restock-1"
    assert generate_recommendations(validation_bi, limit=0) == []


def test_recommendations_dataframe(validation_bi):
    recommendations = generate_recommendations(validation_bi, limit=5)
    frame = recommendations_to_dataframe(recommendations)
    assert list(frame.columns) == ["severity", "module", "title", "issue", "evidence", "impact", "action", "confidence"]
    assert len(frame) == len(recommendations)
    assert recommendations_to_dataframe([]).empty


def test_full_dataset_recommendations_cover_scenarios(full_engine):
    bi = BusinessIntelligence(full_engine)
    recommendations = generate_recommendations(bi, limit=20)
    assert len(recommendations) >= 8
    ids = {rec["id"] for rec in recommendations}
    titles = " | ".join(rec["title"] for rec in recommendations)
    modules = {rec["module"] for rec in recommendations}
    assert {"Inventory", "Finance", "Procurement", "Sales"} <= modules
    assert "overdue-receivables" in ids
    assert "delayed-purchase-orders" in ids
    assert "net-margin" in ids
    assert "low-margin-products" in ids
    assert "declining-products" in ids
    assert "supplier-performance" in ids
    assert "excess-inventory" in ids
    assert "Restock Portable SSD 1TB" in titles
    assert "Review Professional Services cost spike" in titles or "Review Marketing cost spike" in titles
    assert "Release capital tied up in excess stock" in titles
    for rec in recommendations:
        assert rec["supporting_data"]
        for field in TEXT_FIELDS:
            assert rec[field]
