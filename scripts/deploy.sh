#!/bin/bash
# ShopGraph Universal Deployment Script
# Author: Nitin Reddy Bommidi
set -euo pipefail

TARGET="${1:-local}"
VALUES_FILE="${2:-helm/shopgraph/values.yaml}"
NAMESPACE="${NAMESPACE:-shopgraph}"

case "$TARGET" in
  local)
    echo "Deploying ShopGraph (full stack) via Docker Compose..."
    cp -n .env.example .env 2>/dev/null || true
    docker compose build
    docker compose up -d
    echo "ShopGraph deployed. Run 'make urls' for service URLs."
    ;;
  local-lite)
    echo "Deploying ShopGraph (lite stack) via Docker Compose..."
    cp -n .env.example .env 2>/dev/null || true
    docker compose -f docker-compose.yaml -f docker-compose.lite.yaml up -d
    ;;
  k8s|aws|gcp|azure)
    echo "Deploying ShopGraph to Kubernetes via Helm..."
    helm upgrade --install shopgraph ./helm/shopgraph \
      -f "$VALUES_FILE" \
      --namespace "$NAMESPACE" --create-namespace
    ;;
  status)
    docker compose ps 2>/dev/null || kubectl get pods -n "$NAMESPACE" 2>/dev/null || echo "No deployment found"
    ;;
  teardown)
    docker compose down -v 2>/dev/null || true
    helm uninstall shopgraph -n "$NAMESPACE" 2>/dev/null || true
    echo "ShopGraph deployment removed."
    ;;
  *)
    echo "Usage: $0 {local|local-lite|k8s|aws|status|teardown}"
    exit 1
    ;;
esac
