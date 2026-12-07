FROM docker.m.daocloud.io/library/node:24-trixie-slim AS build
WORKDIR /app
ENV NPM_CONFIG_REGISTRY=https://registry.npmmirror.com \
    NPM_CONFIG_REPLACE_REGISTRY_HOST=npmjs \
    NPM_CONFIG_AUDIT=false
COPY frontend/package*.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY frontend/ .
RUN npm run build && npm prune --omit=dev
ARG SOURCE_COMMIT=unknown
RUN node -e 'const fs=require("node:fs"); const sha=process.argv[1]; if (!/^(?:[0-9a-f]{40}|unknown)$/.test(sha)) throw Error("invalid build commit"); const {version}=JSON.parse(fs.readFileSync("package.json","utf8")); fs.writeFileSync("build-info.json",JSON.stringify({service:"frontend",version,commit_sha:sha}))' "$SOURCE_COMMIT"

FROM docker.m.daocloud.io/library/node:24-trixie-slim AS runtime
RUN sed -i -E 's@https?://deb[.]debian[.]org@https://mirrors.tuna.tsinghua.edu.cn@g' /etc/apt/sources.list.d/debian.sources \
    && apt-get -o Acquire::Retries=2 -o Acquire::https::Timeout=30 update \
    && apt-get install -y --no-install-recommends --only-upgrade libzstd1 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ENV NODE_ENV=production
COPY --from=build /app/.output ./.output
COPY --from=build /app/node_modules ./node_modules
COPY frontend/instrumentation.mjs ./
COPY frontend/config ./config
COPY frontend/src/infrastructure/config ./src/infrastructure/config
RUN rm -rf /usr/local/lib/node_modules/npm /usr/local/bin/npm /usr/local/bin/npx \
    && mkdir logs && chown node:node logs
ARG SOURCE_COMMIT=unknown
LABEL org.opencontainers.image.revision=$SOURCE_COMMIT
COPY --from=build --chmod=0444 /app/build-info.json ./build-info.json
USER node
EXPOSE 3000
CMD ["node", "--import", "./instrumentation.mjs", ".output/server/index.mjs"]
