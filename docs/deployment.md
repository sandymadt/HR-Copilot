# Azure AKS Deployment Guide

> **Note: Instructions only, not executed.** These steps describe a reference production deployment on Azure Kubernetes Service (AKS) and have not been run against a live Azure subscription in this repository.

## Prerequisites

- Azure CLI (`az`), `kubectl`, and `helm`
- An Azure Container Registry (ACR)
- Managed PostgreSQL 16 (Azure Database for PostgreSQL Flexible Server with `pgvector` extension enabled)
- Managed Redis (Azure Cache for Redis)

## 1. Provision AKS & ACR

```bash
az group create --name rg-hr-copilot --location eastus
az acr create --resource-group rg-hr-copilot --name hrcopilotacr --sku Basic
az aks create --resource-group rg-hr-copilot --name aks-hr-copilot --node-count 2 --attach-acr hrcopilotacr --generate-ssh-keys
az aks get-credentials --resource-group rg-hr-copilot --name aks-hr-copilot
```

## 2. Build & Push Container Images

```bash
az acr login --name hrcopilotacr
docker build -t hrcopilotacr.azurecr.io/hr-backend:v2 ./backend
docker build -t hrcopilotacr.azurecr.io/hr-mcp:v2 -f mcp-server/Dockerfile .
docker build -t hrcopilotacr.azurecr.io/hr-frontend:v2 ./frontend

docker push hrcopilotacr.azurecr.io/hr-backend:v2
docker push hrcopilotacr.azurecr.io/hr-mcp:v2
docker push hrcopilotacr.azurecr.io/hr-frontend:v2
```

## 3. Enable `pgvector` & Run Alembic Migrations

On Azure PostgreSQL, enable the `vector` extension and run migrations from a one-off Kubernetes Job:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

```bash
kubectl create secret generic hr-copilot-secrets \
  --from-literal=DATABASE_URL="postgresql+asyncpg://<user>:<pass>@<pg-host>:5432/hr_copilot" \
  --from-literal=REDIS_URL="rediss://:<key>@<redis-host>:6380/0" \
  --from-literal=JWT_SECRET_KEY="<strong-random-32+-char-secret>" \
  --from-literal=OPENAI_API_KEY="<key>" \
  --from-literal=ANTHROPIC_API_KEY="<key>"
```

Run `alembic upgrade head` inside the `hr-backend` image with `DEBUG=false` and `CORS_ORIGINS` locked to your production HTTPS domain before exposing the Ingress controller with TLS.
