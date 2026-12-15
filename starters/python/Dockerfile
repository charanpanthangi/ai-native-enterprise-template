FROM python:3.12-slim@sha256:c3d81d25b3154142b0b42eb1e61300024426268edeb5b5a26dd7ddf64d9daf28
WORKDIR /app
COPY src ./src
ENV PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1
RUN useradd --uid 10001 --create-home app
USER 10001
CMD ["python", "-c", "from starter import identity; print(identity('starter'))"]
