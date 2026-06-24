FROM python:3.12-slim

WORKDIR /app
RUN pip install --no-cache-dir uv

COPY pyproject.toml README.md ./
COPY src ./src
RUN uv pip install --system --no-cache .

ENV CODETRIALS_CLOUD_DB=/data/cloud.db
EXPOSE 8765
CMD ["uvicorn", "codetrials_cloud.app:app_factory", "--factory", "--host", "0.0.0.0", "--port", "8765"]
