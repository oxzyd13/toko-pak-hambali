FROM python:3.12-slim

# ping dibutuhkan supaya vuln command injection (admin) terasa nyata
RUN apt-get update && apt-get install -y --no-install-recommends iputils-ping \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY web-application/app.py ./app.py
COPY web-application/README-SPOILER.md ./
COPY uploads ./uploads
# flag_discovery sengaja di /, jadi payload traversal konsisten: ../../flag_discovery/...
COPY flag_discovery /flag_discovery

EXPOSE 8383
CMD ["python3", "app.py"]
