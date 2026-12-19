FROM python:3.12-slim
WORKDIR /app
COPY line.py stations.py server.py setup_db.py producer.py ./
COPY web ./web
ENV BIND=0.0.0.0 PYTHONDONTWRITEBYTECODE=1
USER 10001
CMD ["python","-u","server.py"]
