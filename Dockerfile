# Package the local studio and NVIDIA inference runtime; no hosted-service code.
FROM node:24-bookworm-slim AS node
FROM pytorch/pytorch:2.11.0-cuda12.8-cudnn9-runtime
ENV DEBIAN_FRONTEND=noninteractive PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libsndfile1 python3-venv \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m venv --system-site-packages /opt/music-venv
ENV PATH="/opt/music-venv/bin:${PATH}"
COPY --from=node /usr/local/bin/node /usr/local/bin/node
WORKDIR /app
COPY prototype/techniques/requirements.txt /tmp/requirements.txt
RUN python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cu128 torch==2.11.0 torchaudio==2.11.0 torchvision==0.26.0 \
    && python -m pip install --no-cache-dir muscriptor==0.4.0 -r /tmp/requirements.txt
COPY prototype/techniques/*.py /app/prototype/techniques/
COPY prototype/techniques/active-backend.json /app/prototype/techniques/active-backend.json
COPY prototype/techniques/tab-pitch-data/expanded-technique/classifier.pt /app/prototype/techniques/tab-pitch-data/expanded-technique/classifier.pt
RUN python prototype/techniques/download_separator.py
COPY prototype/dist /app/prototype/dist
COPY prototype/muscriptor-server.cjs /app/prototype/muscriptor-server.cjs
COPY docker /app/docker
COPY LICENSE /app/LICENSE
COPY prototype/techniques/DATASET-LICENSE.txt /app/prototype/techniques/DATASET-LICENSE.txt
RUN useradd --create-home --uid 10001 music \
    && mkdir -p /data/huggingface /data/guitar-cache \
    && chown -R music:music /data /app
ENV HF_HOME=/data/huggingface GUITAR_CACHE_DIR=/data/guitar-cache \
    TORCH_HOME=/data/huggingface/torch TECHNIQUE_DEVICE=cuda MUSIC_DEVICE=cuda HOST=0.0.0.0
USER music
EXPOSE 4181
HEALTHCHECK --interval=15s --timeout=6s --start-period=300s --retries=4 CMD ["python", "/app/docker/healthcheck.py"]
CMD ["python", "/app/docker/start.py"]
