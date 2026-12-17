FROM ghcr.io/astral-sh/uv:0.9.18 AS uv
FROM ghcr.io/immich-app/immich-machine-learning:v3.4.3
COPY --from=uv /uv /bin/uv
ENV UV_PYTHON_INSTALL_DIR=/opt/python
RUN uv venv --python 3.10 /opt/jetson && uv pip install --python /opt/jetson/bin/python 'numpy==1.26.4' 'https://pypi.jetson-ai-lab.io/jp6/cu126/+f/d98/0b934b9a29c1a/onnxruntime_gpu-1.24.0-cp310-cp310-linux_aarch64.whl#sha256=d980b934b9a29c1a9d6f39751edd7662b69fadd75556a10ff363773a58ce0950'
COPY jetson.py /usr/src/jetson.py
RUN sed -i '/^        return ort.InferenceSession(/i\        if self.provider == "CUDAExecutionProvider":\n            from jetson import Session\n            return Session(graph, self)' immich_ml/sessions/ort.py && \
    sed -i 's/available_providers = set(ort.get_available_providers())/available_providers = {"CUDAExecutionProvider", "CPUExecutionProvider"}/' immich_ml/sessions/ort.py
