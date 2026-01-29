#!/bin/bash
# Quick database reset script for development

echo "Checking if Docker is running..."
if ! docker ps > /dev/null 2>&1; then
    echo "ERROR: Docker is not running!"
    echo "Please start Docker and run: docker-compose up -d"
    exit 1
fi

echo "Checking if database container is running..."
if ! docker ps | grep -q "postgres"; then
    echo "Starting database container..."
    docker-compose up -d
    sleep 3
fi

echo "Resetting database..."

# Drop and recreate the database (this is the key step!)
echo "Dropping old database..."
docker exec avoma-db-1 psql -U user -d postgres -c "DROP DATABASE IF EXISTS calendar_audit_db;" 2>/dev/null
echo "Creating fresh database..."
docker exec avoma-db-1 psql -U user -d postgres -c "CREATE DATABASE calendar_audit_db;" 2>/dev/null

# Remove old migrations
rm -f calendar_audit/migrations/0*.py
echo "Removed old migrations"

# Create fresh migrations from models
echo "Creating new migrations..."
python manage.py makemigrations

# Apply migrations
echo "Applying migrations..."
python manage.py migrate

echo ""
echo "Database reset complete!"
echo "You can now run: python manage.py runserver"
