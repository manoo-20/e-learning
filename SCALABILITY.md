# Scalability and Production Guide

This document outlines the scalability features of the Adaptive Learning Platform and how to deploy it in a robust, commercial-grade environment.

## 1. Architecture Overview

The system is designed with a microservices-ready architecture using Docker containers:

*   **Web Server (Flask + Gunicorn)**: Handles HTTP requests. Stateless and horizontally scalable.
*   **Worker Node (Celery)**: Handles heavy background tasks (AI Generation, Notifications).
*   **Database (PostgreSQL)**: Robust relational database for reliable data storage.
*   **Cache/Broker (Redis)**: High-speed caching and message broker for the task queue.

## 2. Key Scalability Features

### A. Horizontal Scaling
Because the application is containerized and stateless (session data is stored in the database/browser), you can run multiple instances of the Web Server behind a load balancer (like Nginx or AWS ALB).

To scale the web server:
```bash
docker-compose up -d --scale web=3
```

### B. Asynchronous Processing
Time-consuming tasks, such as generating course content with Gemini AI, are offloaded to Celery workers. This prevents the main web server from freezing or timing out.

To scale the background workers:
```bash
docker-compose up -d --scale worker=2
```

### C. Database Performance
We use PostgreSQL for production. It handles millions of records efficiently. The configuration is set to use connection pooling (via SQLAlchemy) to manage database load.

## 3. How to Deploy (Production)

### Prerequisites
*   Docker and Docker Compose installed on the server.
*   A domain name pointed to the server IP.
*   Environment variables set in a `.env` file (see `.env.example`).

### Deployment Steps
1.  **Clone the repository** to your production server.
2.  **Set Environment Variables**:
    Ensure `FLASK_ENV=production` and `DATABASE_URL` is set to your production database (or use the containerized one).
3.  **Build and Run**:
    ```bash
    docker-compose up -d --build
    ```
4.  **Database Migration**:
    ```bash
    docker-compose exec web flask db upgrade
    ```

## 4. Monetization Ready

The system includes a `StripeService` (`stripe_service.py`) to handle subscriptions.
- **Subscriptions**: Create plans in Stripe Dashboard.
- **Webhooks**: Configure Stripe Webhooks to `https://your-domain.com/api/billing/webhook`.

## 5. Monitoring

*   **Logs**: `docker-compose logs -f`
*   **Health Checks**: The Docker Compose file includes basic service dependency checks.
