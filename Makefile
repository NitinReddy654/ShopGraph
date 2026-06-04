.PHONY: help build up down restart logs clean status test lint health rebuild

COMPOSE = docker compose

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-24s\033[0m %s\n", $$1, $$2}'

# ===========================
# Docker Lifecycle
# ===========================
build: ## Build all Docker images
	$(COMPOSE) build

up: ## Start all services (full stack)
	$(COMPOSE) up -d

up-lite: ## Start core services only (~8GB RAM)
	$(COMPOSE) -f docker-compose.yaml -f docker-compose.lite.yaml up -d

down: ## Stop all services
	$(COMPOSE) down

restart: ## Restart all services
	$(COMPOSE) down && $(COMPOSE) up -d

clean: ## Stop services and remove all volumes
	$(COMPOSE) down -v --remove-orphans

rebuild: ## Rebuild and restart all services from scratch
	$(COMPOSE) down && $(COMPOSE) build --no-cache && $(COMPOSE) up -d

# ===========================
# Observability
# ===========================
status: ## Show status of all services
	$(COMPOSE) ps

health: ## Check health of all services
	@echo "=== ShopGraph Service Health ===" && $(COMPOSE) ps --format "table {{.Name}}\t{{.Status}}"

logs: ## Tail logs for all services
	$(COMPOSE) logs -f

logs-%: ## Tail logs for a specific service
	$(COMPOSE) logs -f $*

shell-%: ## Open a shell in a container
	$(COMPOSE) exec $* /bin/bash 2>/dev/null || $(COMPOSE) exec $* /bin/sh

# ===========================
# Testing & Quality
# ===========================
test: ## Run Python tests
	python -m pytest tests/ -v --tb=short

lint: ## Lint Python code with flake8
	python -m flake8 airflow/ spark/ kafka/ storage/ ml/ monitoring/ warehouse/ data_quality/ \
		--max-line-length=120 --ignore=E501,W503,E203 --count --statistics

format: ## Format Python code
	black --line-length 120 airflow/ spark/ kafka/ storage/ ml/ monitoring/ warehouse/ data_quality/ tests/
	isort --profile black --line-length 120 airflow/ spark/ kafka/ storage/ ml/ monitoring/ warehouse/ data_quality/ tests/

format-check: ## Check formatting without modifying
	black --check --line-length 120 airflow/ spark/ kafka/ storage/ ml/ monitoring/ warehouse/ data_quality/ tests/
	isort --check-only --profile black --line-length 120 airflow/ spark/ kafka/ storage/ ml/ monitoring/ warehouse/ data_quality/ tests/

validate: ## Validate docker-compose config
	$(COMPOSE) config --quiet && echo "docker-compose.yaml: VALID"

# ===========================
# Pipeline Operations
# ===========================
kafka-topics: ## List Kafka topics
	$(COMPOSE) exec kafka kafka-topics --bootstrap-server localhost:29092 --list

spark-stream: ## Run Spark clickstream streaming job
	$(COMPOSE) exec spark-master spark-submit --master spark://spark-master:7077 /opt/spark_jobs/spark_streaming_clickstream.py

spark-interactions: ## Build interaction matrix via Spark
	$(COMPOSE) exec spark-master spark-submit --master spark://spark-master:7077 /opt/spark_jobs/spark_build_interactions.py

trigger-clickstream: ## Trigger clickstream ingestion DAG
	$(COMPOSE) exec airflow-webserver airflow dags trigger clickstream_ingestion_dag

trigger-features: ## Trigger feature generation DAG
	$(COMPOSE) exec airflow-webserver airflow dags trigger feature_generation_dag

trigger-training: ## Trigger recommendation training DAG
	$(COMPOSE) exec airflow-webserver airflow dags trigger recommendation_training_dag

trigger-scoring: ## Trigger recommendation scoring DAG
	$(COMPOSE) exec airflow-webserver airflow dags trigger recommendation_scoring_dag

trigger-ranking: ## Trigger ranking generation DAG
	$(COMPOSE) exec airflow-webserver airflow dags trigger ranking_generation_dag

trigger-drift: ## Trigger drift monitoring DAG
	$(COMPOSE) exec airflow-webserver airflow dags trigger drift_monitoring_dag

trigger-warehouse: ## Trigger warehouse refresh DAG
	$(COMPOSE) exec airflow-webserver airflow dags trigger warehouse_refresh_dag

trigger-opportunities: ## Trigger opportunity generation DAG
	$(COMPOSE) exec airflow-webserver airflow dags trigger opportunity_generation_dag

list-dags: ## List all Airflow DAGs
	$(COMPOSE) exec airflow-webserver airflow dags list

# ===========================
# Service UIs
# ===========================
urls: ## Show all service URLs
	@echo "=== ShopGraph Service URLs ==="
	@echo "Airflow UI:    http://localhost:8080"
	@echo "Grafana UI:    http://localhost:3000"
	@echo "MinIO Console: http://localhost:9001"
	@echo "MLflow UI:     http://localhost:5001"
	@echo "Spark UI:      http://localhost:8081"
	@echo "Swagger API:   http://localhost:5000/swagger"
	@echo "Prometheus:    http://localhost:9090"
	@echo "Elasticsearch: http://localhost:9200"
	@echo "Kafka:         localhost:9092"

# ===========================
# Deployment
# ===========================
deploy-local: ## Deploy with Docker Compose (full stack)
	./scripts/deploy.sh local

deploy-lite: ## Deploy with Docker Compose (lite)
	./scripts/deploy.sh local-lite

deploy-k8s: ## Deploy to Kubernetes via Helm
	./scripts/deploy.sh k8s

deploy-aws: ## Deploy to AWS EKS
	./scripts/deploy.sh aws

deploy-teardown: ## Remove deployment
	./scripts/deploy.sh teardown
