FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY source_ledger ./source_ledger
RUN pip install --no-cache-dir .
ENV SOURCE_LEDGER_DATA_DIR=/data
VOLUME ["/data"]
EXPOSE 8045
CMD ["source-ledger", "serve", "--host", "0.0.0.0", "--port", "8045"]
