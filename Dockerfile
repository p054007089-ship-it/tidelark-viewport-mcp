FROM python:3.12-slim
WORKDIR /app
COPY viewport.py .
USER nobody
ENTRYPOINT ["python", "-B", "viewport.py"]
