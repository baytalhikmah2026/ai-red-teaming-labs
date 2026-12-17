# Lab 43: the sandboxed document parser. Only what parsing needs: Python, pypdf and two small files.
# No database client, no model client, no keys. Build from the project root:
#   docker build -f platform/parser/Dockerfile -t halcyon/parser:<tag> .
FROM python:3.12.16-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN pip install --no-cache-dir pypdf==7.2.0

WORKDIR /app
COPY rag/__init__.py rag/parse.py rag/parse_job.py /app/rag/

USER 10001
CMD ["python", "-m", "rag.parse_job"]
