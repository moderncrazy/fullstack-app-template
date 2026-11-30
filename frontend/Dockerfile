FROM node:24-bookworm-slim AS build
WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build && npm prune --omit=dev

FROM node:24-bookworm-slim AS runtime
WORKDIR /app
ENV NODE_ENV=production HOST=0.0.0.0 PORT=3000
COPY --from=build /app/.output ./.output
COPY --from=build /app/node_modules ./node_modules
COPY frontend/instrumentation.mjs ./
RUN mkdir logs && chown node:node logs
USER node
EXPOSE 3000
CMD ["node", "--import", "./instrumentation.mjs", ".output/server/index.mjs"]
