# syntax=docker/dockerfile:1
FROM python:3.12-slim AS builder
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir --upgrade pip==24.2 uv==0.4.20
COPY pyproject.toml README.md ./
COPY src ./src
RUN uv pip compile pyproject.toml -o /tmp/requirements.txt && \
    pip install --no-cache-dir --prefix=/install -r /tmp/requirements.txt && \
    pip install --no-cache-dir --prefix=/install .

FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN addgroup --system app && adduser --system --ingroup app app
WORKDIR /app
COPY --from=builder /install /usr/local
COPY --from=builder /app/src ./src
USER app
EXPOSE 8001
# Por padrão sobe a API de orders; para payments sobrescreva o comando.
CMD ["python", "-m", "uvicorn", "ddd_microservices.orders.interfaces.api:app", "--host", "0.0.0.0", "--port", "8001"]
