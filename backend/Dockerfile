# ========================================
# Stage 1: Build dependencies (cached layer)
# ========================================
FROM python:3.11-slim AS builder

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
# No use cache: package size can be smaller, but must redownload package (ENV PIP_NO_CACHE_DIR=1)
# Use cache pip package(default): build faster, image can be bigger because of cache data
#ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

# Install build dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and build wheels
COPY requirements.txt /app/requirements.txt
# build wheels into /wheels and install into /install prefix
# comment if install requirement.txt later 
# RUN pip wheel --wheel-dir /wheels -r requirements.txt && \
#     pip install --no-index --find-links=/wheels --prefix=/install -r requirements.txt
RUN pip install --no-cache-dir --prefix=/install -r /app/requirements.txt
# ========================================
# Stage 2: Runtime (minimal image)
# ========================================
FROM python:3.11-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install runtime dependencies only
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    postgresql-client \
    libpq5 \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Copy installed packages from builder (only runtime files)
COPY --from=builder /install /usr/local

# Copy application code (separate layer for better caching)
COPY app/ /app/app/
COPY alembic/ /app/alembic/
COPY alembic.ini /app/alembic.ini
COPY entrypoint.sh /app/entrypoint.sh
#COPY README.md /app/README.md

# Create storage folders and set permissions
RUN mkdir -p /app/storage/uploads /app/storage/vector_indexes && \
    chown -R root:root /app/storage && \
    chmod +x /app/entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]