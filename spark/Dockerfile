FROM apache/spark:3.5.3-python3

USER root

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl python3-pip \
    && python3 -m pip install --break-system-packages --no-cache-dir psycopg2-binary==2.9.9 \
    && rm -rf /var/lib/apt/lists/*

COPY spark_streaming_clickstream.py /opt/spark_jobs/
COPY spark_build_interactions.py /opt/spark_jobs/

WORKDIR /opt/spark_jobs
