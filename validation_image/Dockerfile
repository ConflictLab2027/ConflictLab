FROM python:3.12-slim
RUN python -m pip install --no-cache-dir pytest==9.2.0
COPY runner.py /opt/runner.py
WORKDIR /work
USER 65532:65532
ENTRYPOINT ["/usr/local/bin/python", "-I", "-B", "/opt/runner.py"]
