FROM python:3.12-slim
COPY viewport.py .
USER nobody
ENTRYPOINT ["python", "-B", "viewport.py"]
