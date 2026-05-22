# syntax=docker/dockerfile:1.7

FROM python:3.11-slim AS dependency-builder
WORKDIR /build

# Network access is intentionally limited to this dependency stage.
COPY pyproject.toml README.md ./
RUN python -m pip wheel --no-cache-dir --wheel-dir /wheels .

FROM python:3.11-slim AS final
WORKDIR /app

COPY --from=dependency-builder /wheels /wheels
COPY src ./src
COPY README.md pyproject.toml ./

# The final packaging stage installs only local artifacts and must pass with
# BuildKit's network disabled for this RUN step.
RUN --network=none python -m pip install --no-index --find-links=/wheels agent-orchestrator && rm -rf /wheels

ENTRYPOINT ["ao"]
