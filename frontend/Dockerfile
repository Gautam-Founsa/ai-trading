# ============================================================
# Frontend Dockerfile — Multi-stage build
# ============================================================

FROM node:20-alpine as base
RUN apk add --no-cache libc6-compat
WORKDIR /app

# ── Dependencies ────────────────────────────────────────
FROM base as dependencies
COPY package*.json ./
RUN npm ci

# ── Development ──────────────────────────────────────────
FROM base as development
COPY package*.json ./
RUN npm ci
COPY . .
EXPOSE 3000
CMD ["npm", "run", "dev"]

# ── Builder ───────────────────────────────────────────────
FROM dependencies as builder
COPY . .
RUN npm run build

# ── Production ────────────────────────────────────────────
FROM base as production

ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1

RUN addgroup --system --gid 1001 nodejs
RUN adduser --system --uid 1001 nextjs

COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs
EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD curl -f http://localhost:3000 || exit 1

CMD ["node", "server.js"]
