FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN python -m pip install --no-cache-dir pytest==8.3.5 pytest-cov==6.0.0
WORKDIR /workspace
USER 65534:65534
