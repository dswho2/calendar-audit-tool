@echo off
REM Quick database reset script for development (Windows)

echo Checking if Docker is running...
docker ps >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker is not running!
    echo Please start Docker Desktop and run: docker-compose up -d
    exit /b 1
)

echo Checking if database container is running...
docker ps | findstr "postgres" >nul 2>&1
if %errorlevel% neq 0 (
    echo Starting database container...
    docker-compose up -d
    timeout /t 3 >nul
)

echo Resetting database...

REM Drop and recreate the database (this is the key step!)
echo Dropping old database...
docker exec avoma-db-1 psql -U user -d postgres -c "DROP DATABASE IF EXISTS calendar_audit_db;" 2>nul
echo Creating fresh database...
docker exec avoma-db-1 psql -U user -d postgres -c "CREATE DATABASE calendar_audit_db;" 2>nul

REM Remove old migrations
if exist calendar_audit\migrations\0*.py (
    del /Q calendar_audit\migrations\0*.py
    echo Removed old migrations
)

REM Create fresh migrations from models
echo Creating new migrations...
venv\Scripts\python.exe manage.py makemigrations

REM Apply migrations
echo Applying migrations...
venv\Scripts\python.exe manage.py migrate

echo.
echo Database reset complete!
echo You can now run: python manage.py runserver
