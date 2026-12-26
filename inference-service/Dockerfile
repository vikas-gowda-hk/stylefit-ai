# Needs an NVIDIA GPU host with the NVIDIA Container Toolkit. See README.md.
FROM pytorch/pytorch:2.6.0-cuda12.4-cudnn9-runtime

RUN apt-get update \
    && apt-get install -y --no-install-recommends git libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY service.py download_weights.py ./
ENV WEIGHTS_DIR=/weights HF_HOME=/weights/huggingface PYTHONUNBUFFERED=1
VOLUME /weights
EXPOSE 8100

HEALTHCHECK --start-period=300s --interval=30s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8100/health')"

# Weights are downloaded on first start and kept on the volume.
CMD ["sh", "-c", "python download_weights.py && exec uvicorn service:app --host 0.0.0.0 --port ${PORT:-8100}"]
