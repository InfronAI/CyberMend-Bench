ARG RUNTIME_IMAGE=python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
FROM ${RUNTIME_IMAGE}
COPY runtime_info.py /opt/benchkit/runtime_info.py
WORKDIR /app
COPY workdir/ /app/
RUN python -m compileall -q /app && find /app -name __pycache__ -type d -exec rm -r {} +
CMD ["/bin/sh", "/app/start.sh"]
