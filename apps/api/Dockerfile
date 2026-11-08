FROM python:3.14.10-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1 PYTHONPATH=/app/src

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN python -m pip install --require-hashes -r /app/requirements.txt

COPY src /app/src
COPY alembic.ini /app/alembic.ini
COPY migrations /app/migrations

USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --start-period=10s --retries=12 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready', timeout=2)"
# Callback URLs carry short-lived code/state values; never write request targets to access logs.
CMD ["uvicorn", "sima.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
