FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 SCIENCE_DB=/data/science.db
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir . && useradd --system --uid 10001 science && mkdir /data && chown science:science /data
USER 10001
EXPOSE 8000
VOLUME ["/data"]
CMD ["uvicorn", "laap_science.api:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
