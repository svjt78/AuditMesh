FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

# Pre-create data directories
RUN mkdir -p /data/registries /data/approvals /data/audit \
    /data/runs /data/datasets /data/artifacts/models \
    /data/monitoring/drift /data/monitoring/performance

EXPOSE 8024

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8024", "--reload"]
