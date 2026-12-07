import os

# Gunicorn configuration auto-loaded from backend/ working directory.
# Default to 1 worker for 512 MB free-tier hosts (e.g., Render) to avoid doubling
# baseline Python + OpenCV memory. Increase via WEB_CONCURRENCY on larger hosts.
workers = int(os.getenv("WEB_CONCURRENCY", "1"))
worker_class = "uvicorn.workers.UvicornWorker"

# Allow generous request timeout for image processing streams on shared CPUs.
timeout = int(os.getenv("GUNICORN_TIMEOUT", "120"))
graceful_timeout = 30
