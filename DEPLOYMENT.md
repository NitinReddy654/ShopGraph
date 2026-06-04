# ShopGraph Deployment Guide

**Author: Nitin Reddy Bommidi**

## Docker Compose (Local)

```bash
make deploy-local        # Full stack
make deploy-lite         # Lite stack (~8GB)
make deploy-teardown     # Remove all services and volumes
```

## Kubernetes (Helm)

```bash
kubectl create namespace shopgraph

kubectl create secret generic shopgraph-postgresql-secret \
  --namespace shopgraph \
  --from-literal=connection-string="$SHOPGRAPH_POSTGRES_CONNECTION_STRING"

helm install shopgraph ./helm/shopgraph \
  --namespace shopgraph \
  --set postgresql.auth.existingSecret=shopgraph-postgresql-secret
```

## AWS (Terraform + Helm)

```bash
cd terraform
terraform init
terraform plan -var="db_password=$SHOPGRAPH_DB_PASSWORD"
terraform apply -var="db_password=$SHOPGRAPH_DB_PASSWORD"
# Then deploy Helm chart pointing to EKS cluster
make deploy-aws
```

## CI/CD

GitHub Actions pipeline (`.github/workflows/ci.yml`):
1. Lint (flake8, black)
2. Python tests (pytest)
3. .NET build
4. Docker build matrix (airflow, spark, kafka, API)
5. Docker Compose validation
6. Pipeline gate

## Monitoring Setup

1. Prometheus scrapes API at `/health` every 30s
2. Grafana dashboard auto-provisioned from `monitoring/grafana-shopgraph-dashboard.json`
3. InfluxDB stores recommendation quality time-series
4. Drift monitoring DAG runs daily

## Snowflake Setup (Optional)

```bash
# Set credentials in .env or your deployment secret manager
SNOWFLAKE_ACCOUNT=
SNOWFLAKE_USER=
SNOWFLAKE_PASSWORD=

# Initialize warehouse schema
snowsql -a $SNOWFLAKE_ACCOUNT -u $SNOWFLAKE_USER -f warehouse/snowflake/init_warehouse.sql
```

PostgreSQL serves as fallback when Snowflake is not configured.
