FROM python:3.10-slim

WORKDIR /app

RUN pip install --no-cache-dir kafka-python==2.0.2

COPY clickstream_producer.py .

CMD ["python", "clickstream_producer.py"]
