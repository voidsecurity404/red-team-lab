# router — dual-homed gateway, intentionally vulnerable admin UI.
FROM docker.io/library/python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends iputils-ping curl iproute2 \
    && pip install --no-cache-dir flask \
    && rm -rf /var/lib/apt/lists/*

COPY app.py /app/app.py
WORKDIR /app
EXPOSE 80
CMD ["python", "app.py"]
