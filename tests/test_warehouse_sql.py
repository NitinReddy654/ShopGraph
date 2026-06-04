"""ShopGraph warehouse SQL schema tests."""

import os

ROOT = os.path.join(os.path.dirname(__file__), "..")


def test_warehouse_has_dimensions():
    with open(os.path.join(ROOT, "scripts", "init_warehouse.sql")) as f:
        sql = f.read()
    assert "dim_customer" in sql
    assert "dim_product" in sql
    assert "dim_category" in sql
    assert "dim_brand" in sql
    assert "dim_date" in sql


def test_warehouse_has_facts():
    with open(os.path.join(ROOT, "scripts", "init_warehouse.sql")) as f:
        sql = f.read()
    assert "fct_interactions" in sql
    assert "fct_orders" in sql
    assert "fct_recommendations" in sql
    assert "fct_rankings" in sql


def test_warehouse_has_marts():
    with open(os.path.join(ROOT, "scripts", "init_warehouse.sql")) as f:
        sql = f.read()
    assert "mart_recommendation_quality" in sql
    assert "mart_customer_preferences" in sql
    assert "mart_product_affinity" in sql
    assert "mart_recommendation_opportunities" in sql


def test_warehouse_has_indexes():
    with open(os.path.join(ROOT, "scripts", "init_warehouse.sql")) as f:
        sql = f.read()
    assert "CREATE INDEX" in sql


def test_snowflake_ddl_exists():
    path = os.path.join(ROOT, "warehouse", "snowflake", "init_warehouse.sql")
    assert os.path.exists(path)
    with open(path) as f:
        sql = f.read()
    assert "SHOPGRAPH_DB" in sql
    assert "FCT_RECOMMENDATIONS" in sql
