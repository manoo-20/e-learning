@echo off
echo ===================================================
echo Starting Adaptive Learning System in Production Mode
echo ===================================================
echo.
echo This will spin up:
echo 1. Web Application (Flask + Gunicorn)
echo 2. Database (PostgreSQL)
echo 3. Background Worker (Celery)
echo 4. Cache (Redis)
echo.

docker-compose up --build

echo.
echo If applications failed to start, make sure Docker Desktop is running.
pause
