# phone — internal-only vulnerable companion API (Nexus-X).
FROM docker.io/library/python:3.12-slim

RUN pip install --no-cache-dir flask

COPY app.py /app/app.py
COPY data /data
WORKDIR /app
EXPOSE 80
CMD ["python", "app.py"]
