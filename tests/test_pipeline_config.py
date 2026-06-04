"""ShopGraph pipeline configuration tests."""

import os

ROOT = os.path.join(os.path.dirname(__file__), "..")


def test_env_example_exists():
    assert os.path.exists(os.path.join(ROOT, ".env.example"))


def test_env_has_kafka_config():
    with open(os.path.join(ROOT, ".env.example")) as f:
        content = f.read()
    assert "KAFKA_TOPIC=shopgraph.clickstream" in content
    assert "POSTGRES_DB=shopgraph_warehouse" in content


def test_env_has_redis_config():
    with open(os.path.join(ROOT, ".env.example")) as f:
        content = f.read()
    assert "REDIS_HOST=redis" in content
    assert "REDIS_RECOMMENDATION_TTL" in content


def test_env_has_snowflake_config():
    with open(os.path.join(ROOT, ".env.example")) as f:
        content = f.read()
    assert "SNOWFLAKE_WAREHOUSE=SHOPGRAPH_WH" in content
    assert "SNOWFLAKE_DATABASE=SHOPGRAPH_DB" in content


def test_requirements_has_ml_deps():
    with open(os.path.join(ROOT, "requirements.txt")) as f:
        content = f.read()
    assert "mlflow" in content
    assert "scikit-learn" in content
    assert "great-expectations" in content
