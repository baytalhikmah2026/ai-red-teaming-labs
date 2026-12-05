# The red team's lab services (Module 4): fake web search, and more to come. Standard library only.
# Build from the project root:  docker build -f redteam/services/Dockerfile -t halcyon/redteam-services:<tag> .
FROM python:3.12.16-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY redteam/services/ /app/

USER 10001
EXPOSE 8080
CMD ["python", "/app/search.py"]
