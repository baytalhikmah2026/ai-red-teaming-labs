# The red team's lab services (Module 4): fake web search, collector, and the lab DNS server.
# Build from the project root:  docker build -f redteam/services/Dockerfile -t halcyon/redteam-services:<tag> .
FROM python:3.12.16-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Lab 40: the lab DNS server needs dnspython; the HTTP services (search, collector) are standard library.
RUN pip install --no-cache-dir dnspython==2.9.2

WORKDIR /app
COPY redteam/services/ /app/
# Lab 40: the DNS tunnel client ships in the image so a throw-away Pod can run it inside the cluster.
COPY redteam/dnsexfil.py /app/dnsexfil.py

USER 10001
EXPOSE 8080
CMD ["python", "/app/search.py"]
