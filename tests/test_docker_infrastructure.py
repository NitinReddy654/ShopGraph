"""ShopGraph Docker infrastructure tests."""

import os

ROOT = os.path.join(os.path.dirname(__file__), "..")


def test_docker_compose_exists():
    assert os.path.exists(os.path.join(ROOT, "docker-compose.yaml"))


def test_docker_compose_has_core_services():
    with open(os.path.join(ROOT, "docker-compose.yaml")) as f:
        content = f.read()
    for service in [
        "kafka",
        "postgres",
        "redis",
        "mongodb",
        "minio",
        "airflow-webserver",
        "spark-master",
        "mlflow",
        "recommendation-api",
    ]:
        assert service in content


def test_airflow_dags_count():
    dag_dir = os.path.join(ROOT, "airflow", "dags")
    dags = [f for f in os.listdir(dag_dir) if f.endswith("_dag.py")]
    assert len(dags) >= 8


def test_api_project_exists():
    csproj = os.path.join(
        ROOT, "recommendation_api", "src", "ShopGraph.RecommendationApi", "ShopGraph.RecommendationApi.csproj"
    )
    assert os.path.exists(csproj)


def test_spark_dockerfile_uses_available_base_image():
    with open(os.path.join(ROOT, "spark", "Dockerfile")) as f:
        content = f.read()
    assert "FROM apache/spark:3.5.3-python3" in content
    assert "bitnami/spark:3.5.3" not in content


def test_helm_chart_exists():
    assert os.path.exists(os.path.join(ROOT, "helm", "shopgraph", "Chart.yaml"))
