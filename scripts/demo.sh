#!/usr/bin/env bash
set -euo pipefail

API_BASE="${API_BASE:-http://localhost:8024}"

echo "Seeding registries..."
curl -s -X POST "${API_BASE}/demo/seed" | jq .

echo "Running full demo..."
curl -s -X POST "${API_BASE}/demo/run-full" | jq .

echo "Listing models..."
curl -s "${API_BASE}/registry/models" | jq .

echo "Listing approvals..."
curl -s "${API_BASE}/approvals" | jq .

echo "Listing runs..."
curl -s "${API_BASE}/runs" | jq .

echo "Monitoring check..."
curl -s -X POST "${API_BASE}/monitoring/check" | jq .
