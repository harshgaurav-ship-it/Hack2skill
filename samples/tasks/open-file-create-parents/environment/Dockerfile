FROM python:3.12-slim
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY repository.bundle /tmp/repository.bundle
RUN git clone /tmp/repository.bundle /workspace/repo \
    && cd /workspace/repo \
    && git checkout --detach cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 \
    && python -m pip install --no-cache-dir pytest \
    && python -m pip install --no-cache-dir -e .
WORKDIR /workspace/repo
CMD ["bash"]
