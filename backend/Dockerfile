FROM ghcr.m.daocloud.io/astral-sh/uv:0.12.2 AS uv
FROM docker.m.daocloud.io/library/python:3.12-slim AS build
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy \
    UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple
COPY backend/pyproject.toml backend/uv.lock backend/.python-version ./
# Rewrite mirror URLs only in this stage's copy. Keep locked versions and artifact hashes.
RUN --mount=type=cache,target=/root/.cache/uv sed -i \
    -e 's@https://pypi.org/simple@https://pypi.tuna.tsinghua.edu.cn/simple@g' \
    -e 's@https://files.pythonhosted.org/packages/@https://pypi.tuna.tsinghua.edu.cn/packages/@g' uv.lock \
    && uv sync --locked --no-dev --no-install-project
ARG SOURCE_COMMIT=unknown
RUN python -c 'import json, re, sys, tomllib; from pathlib import Path; sha=sys.argv[1]; assert re.fullmatch(r"(?:[0-9a-f]{40}|unknown)", sha); version=tomllib.loads(Path("pyproject.toml").read_text())["project"]["version"]; Path("build-info.json").write_text(json.dumps(dict(service="backend", version=version, commit_sha=sha)))' "$SOURCE_COMMIT"

FROM docker.m.daocloud.io/library/python:3.12-slim AS runtime
RUN sed -i -E 's@https?://deb[.]debian[.]org@https://mirrors.tuna.tsinghua.edu.cn@g' /etc/apt/sources.list.d/debian.sources \
    && apt-get -o Acquire::Retries=2 -o Acquire::https::Timeout=30 update \
    && apt-get install -y --no-install-recommends --only-upgrade libzstd1 \
    && rm -rf /var/lib/apt/lists/*
ARG SOURCE_COMMIT=unknown
LABEL org.opencontainers.image.revision=$SOURCE_COMMIT
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY --from=build /app/.venv ./.venv
COPY --from=build --chmod=0444 /app/build-info.json ./build-info.json
COPY backend/app ./app
COPY backend/config ./config
RUN mkdir logs && chown 10001:10001 logs
USER 10001:10001
EXPOSE 8000
CMD ["/app/.venv/bin/python", "-m", "app.serve"]
