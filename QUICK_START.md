# ShopGraph Quick Start

**Author: Nitin Reddy Bommidi**

## Prerequisites

- Docker & Docker Compose v2+
- Python 3.10+ (for local tests)
- .NET 8 SDK (for API development)
- 16 GB RAM (full stack) or 8 GB (lite mode)
- Make

## 1. Configure

```bash
cp .env.example .env
```

## 2. Start the Platform

```bash
# Full stack (~16GB RAM)
make build
make up

# Lite stack (~8GB RAM, disables ES/InfluxDB/MLflow)
make up-lite
```

## 3. Verify Services

```bash
make health
make urls
```

## 4. Trigger Pipelines

```bash
make trigger-clickstream      # Validate and archive clickstream
make trigger-features         # Generate recommendation features
make trigger-training         # Train CF model + MLflow logging
make trigger-scoring          # Score and cache in Redis
make trigger-ranking          # Generate category rankings
make trigger-warehouse        # Refresh warehouse
make trigger-opportunities    # Generate business opportunities
```

## 5. Test the API

```bash
# Personalized recommendations (includes whyRecommended + explanationFactors from Redis)
curl http://localhost:5000/recommendations/1001 | jq .

# Similar products
curl http://localhost:5000/products/101/similar

# Category rankings
curl http://localhost:5000/rankings/Electronics

# Customer preferences
curl http://localhost:5000/customer-preferences/1001

# Business opportunities
curl http://localhost:5000/recommendation-opportunities

# Swagger UI
open http://localhost:5000/swagger
```

## 6. Run Tests

```bash
pip install -r requirements.txt
make test
make lint
```

## Service URLs

| Service | URL | Credentials |
|---------|-----|-------------|
| Airflow | http://localhost:8080 | `AIRFLOW_ADMIN_USER` / `AIRFLOW_ADMIN_PASSWORD` |
| Grafana | http://localhost:3000 | `GRAFANA_ADMIN_USER` / `GRAFANA_ADMIN_PASS` |
| MinIO | http://localhost:9001 | `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` |
| MLflow | http://localhost:5001 | — |
| Spark UI | http://localhost:8081 | — |
| Swagger API | http://localhost:5000/swagger | — |
| Prometheus | http://localhost:9090 | — |
| Elasticsearch | http://localhost:9200 | — |
