# ShopGraph — Real-Time E-commerce Recommendation & Ranking Platform

**Author: Nitin Reddy Bommidi**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![.NET](https://img.shields.io/badge/.NET_8-512BD4?logo=dotnet&logoColor=white)](https://dotnet.microsoft.com/)
[![Airflow](https://img.shields.io/badge/Airflow-2.7.3-017CEE?logo=apacheairflow&logoColor=white)](https://airflow.apache.org/)
[![Spark](https://img.shields.io/badge/Spark-3.5.3-E25A1C?logo=apachespark&logoColor=white)](https://spark.apache.org/)
[![Kafka](https://img.shields.io/badge/Kafka-7.5.0-231F20?logo=apachekafka&logoColor=white)](https://kafka.apache.org/)
[![MLflow](https://img.shields.io/badge/MLflow-2.9.2-0194E2?logo=mlflow&logoColor=white)](https://mlflow.org/)
[![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)](https://redis.io/)
[![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)

A **production-grade, fully containerized recommendation platform** that ingests real-time clickstream events, builds customer-product interaction graphs, generates personalized recommendations, ranks products, and serves low-latency recommendations through APIs — with full ML lifecycle management and observability.

## Project Overview

ShopGraph solves the challenge modern e-commerce companies face: converting millions of daily customer interactions (views, searches, clicks, cart additions, purchases, wishlists) into actionable, personalized product recommendations delivered in real time.

## Problem Statement

Most e-commerce businesses struggle to:
- Deliver personalized recommendations in real time
- Rank products based on customer preferences
- Convert clickstream data into actionable recommendations
- Measure recommendation quality and business impact
- Serve recommendations with low latency
- Track model performance over time

## Business Value

- **Increased conversion**: Personalized recommendations drive higher click-through and purchase rates
- **Reduced latency**: Redis-backed serving delivers recommendations in milliseconds
- **Data-driven decisions**: Recommendation quality metrics (Recall@K, NDCG, MAP) tracked in MLflow
- **Prescriptive analytics**: Opportunity engine identifies cross-sell and upsell revenue potential
- **Production reliability**: Great Expectations gates, drift monitoring, and full observability

## Architecture Diagram

```mermaid
graph TB
    subgraph Sources
        KP[Clickstream Producer]
        MYSQL[(MySQL Source DB)]
    end

    subgraph Streaming
        KAFKA[Kafka shopgraph.clickstream]
        SPARK[Spark Structured Streaming]
    end

    subgraph Storage
        MINIO[MinIO Data Lake]
        PG[(PostgreSQL Warehouse)]
        MONGO[(MongoDB Events)]
        REDIS[(Redis Cache)]
        ES[(Elasticsearch)]
        INFLUX[(InfluxDB Metrics)]
    end

    subgraph ML
        CF[Collaborative Filtering]
        RANK[Ranking Engine]
        MLFLOW[MLflow Tracking]
        GE[Great Expectations]
    end

    subgraph Orchestration
        AF[Airflow 8 DAGs]
    end

    subgraph Serving
        API[.NET 8 Recommendation API]
    end

    subgraph Observability
        PROM[Prometheus] --> GRAF[Grafana]
    end

    KP --> KAFKA --> SPARK
    SPARK --> MINIO
    SPARK --> PG
    SPARK --> MONGO
    AF --> CF --> MLFLOW
    CF --> REDIS
    RANK --> REDIS
    REDIS --> API
    PG --> API
    ES --> API
    PROM --> API
```

## Streaming Data Flow

```
Clickstream Producer → Kafka (shopgraph.clickstream) → Spark Structured Streaming
  → MinIO (Parquet, partitioned by event_type/date)
  → PostgreSQL (stg_interactions)
  → MongoDB (event store)
```

## Recommendation Workflow

```
Interactions → Feature Engineering → CF Training (TruncatedSVD + Cosine + KNN)
  → MLflow Experiment Tracking → Quality Evaluation (Recall@K, NDCG, MAP)
  → Rule-Based Explainability → Redis Cache → .NET API Serving
```

## Recommendation Explainability

Each recommended product includes a deterministic, rule-based **why recommended** explanation built from existing platform signals (no GenAI):

| Signal | What it explains |
|--------|------------------|
| `category_affinity` | Product matches the customer's preferred category |
| `recent_interactions` | Recent browsing in the same category |
| `similar_user_behavior` | Similar customers engaged with this product |
| `item_similarity` | Product is similar to items the customer already viewed |
| `product_popularity` | Product ranks highly in catalog popularity |
| `ranking_score` | Collaborative-filtering match strength and rank |
| `purchase_likelihood` | Ranking model purchase probability |

Explanations are generated in `ml/recommendation_explainability.py` during the `recommendation_scoring_dag`, cached in Redis, and returned by the API.

**Example API response** (`GET /recommendations/1001`):

```json
{
  "customerId": 1001,
  "source": "redis",
  "recommendations": [
    {
      "productId": 108,
      "score": 0.85,
      "rank": 1,
      "whyRecommended": "Recommended because Strong affinity for Electronics based on your browsing history; High collaborative-filtering match (score 0.85, rank #1)",
      "explanationFactors": [
        { "signal": "category_affinity", "weight": 0.9, "reason": "Strong affinity for Electronics based on your browsing history" },
        { "signal": "ranking_score", "weight": 0.85, "reason": "High collaborative-filtering match (score 0.85, rank #1)" }
      ]
    }
  ]
}
```

## Ranking Workflow

```
Category Products → Blended Scoring (CF affinity + popularity + purchase likelihood + recency)
  → fct_rankings → Redis Cache → GET /rankings/{category}
```

## Feature Engineering Design

| Feature | Description |
|---------|-------------|
| User activity metrics | Total events, weighted interactions, unique products |
| Product engagement | Views, clicks, purchases, conversion rate |
| Category affinity | Per-customer category preference scores |
| Interaction matrix | Weighted user-product graph (view=1, purchase=5) |
| Recency metrics | Days since last activity |

## MLflow Tracking Strategy

- Experiment: `shopgraph_recommendations`
- Logged: model type, hyperparameters, Recall@K, Precision@K, MAP, NDCG, coverage, diversity
- Artifacts: trained CF model, recommendation CSVs
- Model leaderboard via tagged runs

## Warehouse Design

Kimball star schema with 5 dimensions, 4 facts, and 4 analytics marts. See [ARCHITECTURE.md](ARCHITECTURE.md) for full schema.

## API Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/recommendations/{customerId}` | Personalized top-N recommendations with `whyRecommended` and `explanationFactors` |
| GET | `/products/{productId}/similar` | Similar products via item-item CF |
| GET | `/rankings/{category}` | Ranked products for a category |
| GET | `/customer-preferences/{customerId}` | Customer preference scorecard |
| GET | `/recommendation-opportunities` | Prescriptive business opportunities |
| GET | `/health` | Aggregated health check |
| GET | `/swagger` | Interactive API documentation |

## Monitoring Strategy

- **Prometheus**: API health, Kafka lag, pipeline metrics
- **Grafana**: Recommendation quality trends, API latency, model freshness, cache hit rate
- **InfluxDB**: Time-series recommendation scores and quality metrics
- **Drift monitoring DAG**: Quality degradation and popularity shift detection

## Quick Start

```bash
cp .env.example .env
make build && make up
make health && make urls
make trigger-training
```

## Deployment Guide

See [DEPLOYMENT.md](DEPLOYMENT.md) for Docker Compose, Helm, Kubernetes, and Terraform instructions.

## Environment Variables

See [.env.example](.env.example) for all configuration. Key variables:

| Section | Variables |
|---------|-----------|
| Database | `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` |
| Kafka | `KAFKA_BROKER`, `KAFKA_TOPIC` |
| Redis | `REDIS_HOST`, `REDIS_RECOMMENDATION_TTL` |
| MLflow | `MLFLOW_TRACKING_URI`, `MLFLOW_EXPERIMENT_NAME` |
| Snowflake | `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_WAREHOUSE`, `SNOWFLAKE_DATABASE` |

## Operational Interfaces

| Interface | Purpose |
|-----------|---------|
| Airflow | Pipeline orchestration across ingestion, feature generation, training, scoring, ranking, drift monitoring, warehouse refresh, and opportunity generation |
| MLflow | Experiment tracking, model artifacts, recommendation quality metrics, and run comparison |
| Grafana | Service health, API latency, model freshness, cache hit rate, and recommendation quality trends |
| Swagger | Interactive exploration of recommendation, ranking, similarity, preference, opportunity, and health endpoints |

## Production Readiness

- **Containerized deployment**: Docker Compose brings up the local platform, while Helm and Terraform assets support Kubernetes and AWS deployment paths.
- **Data quality enforcement**: Great Expectations gates validate event integrity, duplicate prevention, ID ranges, and score bounds before downstream tasks proceed.
- **Model governance**: MLflow records hyperparameters, quality metrics, model artifacts, and leaderboard tags for recommendation experiments.
- **Serving reliability**: Redis-backed recommendation and ranking payloads support low-latency API responses with PostgreSQL and Elasticsearch integrations for product and preference lookups.
- **Observability**: Prometheus, Grafana, InfluxDB, structured API logs, and drift-monitoring DAGs provide health, freshness, and quality visibility.

## License

MIT License — Author: Nitin Reddy Bommidi
