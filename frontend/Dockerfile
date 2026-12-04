# Frontend (Next.js) for Docker-oppsettet. Vanlig oppstart er fortsatt `npm run dev` (se README).
FROM node:22-slim AS bygg
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Leses av next.config.ts når appen bygges: /api/* videresendes til backend-containeren.
ARG BACKEND_URL=http://backend:8000
ENV BACKEND_URL=$BACKEND_URL \
    NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM node:22-slim
WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1
COPY package.json package-lock.json ./
RUN npm ci --omit=dev && npm cache clean --force
COPY --from=bygg /app/.next ./.next
COPY next.config.ts ./
USER node
EXPOSE 3000
CMD ["npx", "next", "start", "-H", "0.0.0.0", "-p", "3000"]
