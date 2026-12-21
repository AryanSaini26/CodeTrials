FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir pytest==7.4.4 mpmath==1.3.0 hypothesis==6.100.0
COPY inside.py /runner.py
USER 65534
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
WORKDIR /tmp
ENTRYPOINT ["python","/runner.py"]
