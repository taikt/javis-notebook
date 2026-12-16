# Stage 1: Dependencies (cached)
FROM node:20-alpine AS deps
WORKDIR /app

# copy lock + package first for better cache
COPY package.json package-lock.json ./

# create temporary .npmrc to auth to GitHub Packages for @github scope,
# install deps and copilot-cli, then remove .npmrc so token is not persisted.
RUN --mount=type=cache,target=/root/.npm \
    npm ci --prefer-offline --no-audit

# Stage 2: Builder
FROM node:20-alpine AS builder
WORKDIR /app
ENV CI=true
ENV NODE_ENV=production

ARG VITE_API_BASE_URL=http://localhost:8000/api/v1
ARG VITE_GOOGLE_CLIENT_ID=""
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}
ENV VITE_GOOGLE_CLIENT_ID=${VITE_GOOGLE_CLIENT_ID}

# copy package files so npm can read scripts
COPY package.json package-lock.json ./

# copy installed node_modules from deps stage
COPY --from=deps /app/node_modules ./node_modules

# copy full project context (dockerignore prevents node_modules/dist etc)
COPY . .

# build
RUN npm run build

# Stage 3: runtime (nginx)
FROM nginx:stable-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget --quiet --tries=1 --spider http://localhost/health || exit 1

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]