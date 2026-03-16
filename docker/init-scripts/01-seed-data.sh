#!/bin/bash
# Auto-load seed data on first container startup

set -e

echo "Loading seed data..."

# Wait for PostgreSQL to be ready
until psql -U dataforge -d dataforge_platform -c '\q'; do
  echo "Postgres is unavailable - sleeping"
  sleep 1
done

# Load seed data if not already loaded
COUNT=$(psql -U dataforge -d dataforge_platform -t -c "SELECT COUNT(*) FROM erp_systems;")

if [ "$COUNT" -eq 0 ]; then
  echo "Seed data not found, loading..."
  psql -U dataforge -d dataforge_platform -f /docker-entrypoint-initdb.d/seed_data.sql
  echo "Seed data loaded successfully!"
else
  echo "Seed data already exists, skipping..."
fi