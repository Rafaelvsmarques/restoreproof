FROM python:3.12-slim
WORKDIR /app
RUN useradd --create-home --uid 10001 restoreproof
COPY restoreproof ./restoreproof
USER restoreproof
ENTRYPOINT ["python", "-m", "restoreproof"]
