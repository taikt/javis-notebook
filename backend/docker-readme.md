cd backend
# build
<!-- $env:DOCKER_BUILDKIT=1; docker compose -f docker-compose.yml build -->
docker compose -f docker-compose.yml build

# start all docker
<!-- auto build if image is not read -->

docker compose -f docker-compose.yml up -d 

# stop only (keep containers so they can be started again)
docker compose -f docker-compose.yml stop
# or (older version)
docker-compose -f docker-compose.yml stop

# stop and remove containers + network (do not delete volumes)
docker compose -f docker-compose.yml down
# also remove volumes
docker compose -f docker-compose.yml down -v
# check log
docker logs notebook_backend

# build docker
docker compose -f docker-compose.yml build backend

# force rebuild image
docker compose -f docker-compose.yml up -d --build --force-recreate backend

# only start a specific service
docker compose -f docker-compose.yml up -d db redis

# access from bash
docker exec -it notebook_backend bash

# Install docker without requirement.txt
docker run -it --rm --name notebook_backend \
  -v "$(pwd)/app":/app/app \
  -v "$(pwd)/requirements.txt":/app/requirements.txt \
  --entrypoint bash \
  taikt/javis-notebook-backend-x64:1.0

<!-- 
after access container:
pip install -r /app/requirements.txt
-->

# clear cache
docker system prune -a

# Docker deploy

<!-- Mac M1/M2/M3: use the arm64 image or installer
Mac Intel, Windows, generic Linux: use amd64 (x64) 

Intel arch. build on Window 
$env:DOCKER_BUILDKIT=1; docker build -f backend/Dockerfile -t taikt/javis-notebook-backend-x64:1.0 ./backend

<!-- Apple arch. build on Macbook/linux -->
DOCKER_BUILDKIT=1 docker build -f backend/Dockerfile -t taikt/javis-notebook-backend-arm64:1.0 ./backend

docker login
docker push taikt/javis-notebook-amd64:1.0

## Run docker
docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d
docker compose -f docker-compose.prod.yml logs -f backend
curl http://localhost:8000/api/v1/health

### verify the upload/index directories exist
docker compose -f docker-compose.prod.yml exec backend ls -la /app/storage/uploads /app/storage/vector_indexes

### verify pg_isready is in the image and alembic is available
docker compose -f docker-compose.prod.yml exec backend which pg_isready || true
docker compose -f docker-compose.prod.yml exec backend alembic --version || true


### rebuild
#### remove the old image
docker rmi taikt/javis-notebook-backend:1.0 || true
docker builder prune --force
#### rebuild again
docker build -t taikt/javis-notebook-backend:1.0 ./backend
#### check size
docker images taikt/javis-notebook-backend:1.0

### check the size of components in the image
docker run --rm --entrypoint /bin/sh taikt/javis-notebook-backend:1.0 -c \
  "du -sh /usr/local/lib/python*  /app  /var/lib/apt/lists /root/.cache 2>/dev/null | sort -h"

docker run --rm --entrypoint /bin/sh taikt/javis-notebook-backend:1.0 -c \
"du -sh /usr/local/lib/python3.11/site-packages/* 2>/dev/null | sort -h | tail -n 30"

docker run --rm --entrypoint /bin/sh taikt/javis-notebook-backend:1.0 -c "ls -la /app/storage || true; du -sh /app/storage/* 2>/dev/null || true"
docker run --rm --entrypoint /bin/sh taikt/javis-notebook-backend:1.0 -c "ls -la /app/alembic || true; ls -la /app/alembic/versions || true"

docker history taikt/javis-notebook-backend:1.0 --no-trunc

#### check storage inside the image
docker run --rm --entrypoint /bin/sh taikt/javis-notebook-backend:1.0 -c "du -sh /app/storage || true; ls -la /app/storage || true"

#### check that migrations and code are in the image
docker run --rm --entrypoint /bin/sh taikt/javis-notebook-backend:1.0 -c "ls -la /app/alembic; ls -la /app/app"

### optional: clean up unused images/containers
docker image prune -a --filter "until=24h"
docker container prune