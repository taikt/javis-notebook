## Setup project

```bash
cd javis-notebook
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install @tanstack/react-query axios react-router-dom zustand
npm install -g @github/copilot-cli
npm install -D @types/node
```

## Run Web client

```bash
npm run dev
# => http://localhost:5173
```

if error:

```bash
Remove-Item -Recurse -Force node_modules
Remove-Item -Force package-lock.json
npm install
npm run dev
```

## Dockerize

### Intel arch

```bash
cd frontend
$env:DOCKER_BUILDKIT=1; docker build -t taikt/javis-notebook-frontend-x64:1.0 .
```

### Apple arch

```bash
DOCKER_BUILDKIT=1 docker build -t taikt/javis-notebook-frontend-arm64:1.0 .
```

## Push image

```bash
docker login
docker push taikt/javis-notebook-frontend:1.0
```