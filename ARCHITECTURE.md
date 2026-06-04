# ShopGraph Architecture

**Author: Nitin Reddy Bommidi**

## System Overview

ShopGraph is a containerized microservices platform implementing a Lambda architecture (batch + streaming) for e-commerce recommendation and ranking.

## Service Topology (20 services)

| Tier | Services |
|------|----------|
| Data | Zookeeper, Kafka, MySQL, PostgreSQL, Redis, MongoDB, MinIO, InfluxDB, Elasticsearch |
| Processing | Spark Master, Spark Worker, Kafka Producer |
| Orchestration | Airflow (init, webserver, scheduler) |
| ML | MLflow |
| API | .NET 8 Recommendation API |
| Monitoring | Prometheus, Grafana |

## Airflow DAGs

| DAG | Schedule | Purpose |
|-----|----------|---------|
| `clickstream_ingestion_dag` | Daily | Validate events, build interaction matrix, archive to MinIO |
| `feature_generation_dag` | Daily | Generate user/product features and category affinity |
| `recommendation_training_dag` | Daily | Train CF model, evaluate, log to MLflow |
| `recommendation_scoring_dag` | Every 4h | Score all users, cache in Redis |
| `ranking_generation_dag` | Every 6h | Generate category rankings, cache in Redis |
| `drift_monitoring_dag` | Daily | Monitor quality and popularity drift |
| `warehouse_refresh_dag` | Hourly | Load dims, facts, refresh marts |
| `opportunity_generation_dag` | Daily | Generate prescriptive business opportunities |

## Warehouse Schema

### Dimensions
- `dim_customer`, `dim_product`, `dim_category`, `dim_brand`, `dim_date`

### Facts
- `fct_interactions`, `fct_orders`, `fct_recommendations`, `fct_rankings`

### Analytics Marts
- `mart_recommendation_quality`, `mart_customer_preferences`, `mart_product_affinity`, `mart_recommendation_opportunities`

## Recommendation Methodology

1. **Implicit-feedback matrix**: Weighted user-item interactions (view=1, click=2, cart=3, wishlist=3, purchase=5)
2. **Item-item cosine similarity**: "Similar products" via product co-occurrence
3. **User-user KNN**: "Similar users" via interaction pattern matching
4. **TruncatedSVD**: Latent factor embeddings for personalized scoring
5. **Popularity fallback**: Cold-start users receive trending products

## Recommendation Explainability

Rule-based explanations (`ml/recommendation_explainability.py`) attach to each Redis payload during `recommendation_scoring_dag`:

- Seven signals: category affinity, recent interactions, similar-user behavior, item similarity, popularity, ranking score, purchase likelihood
- Deterministic factor sorting by weight and fixed signal priority
- `WhyRecommended` summary string built from top 3 factors
- Served via `GET /recommendations/{customerId}` (Redis path includes full explanations)

## Ranking Methodology

Blended score = 0.3 × CF affinity + 0.25 × popularity + 0.25 × purchase likelihood + 0.2 × recency

## Data Quality Gates

Great Expectations validates:
- Event schema completeness (no null IDs)
- Valid customer/product ID ranges
- No duplicate event IDs
- Recommendation scores in [0, 1]
- Ranking scores in [0, 1]

Failures halt downstream DAG tasks.

## API Architecture

Layered .NET 8 service:
- Controllers → Services (interfaces) → Redis/PostgreSQL
- Options pattern with ValidateOnStart()
- Serilog structured logging with request-ID correlation
- Polly retry policies on HTTP clients
- Tag-based health checks (postgres, redis, mlflow)
