COMPOSE ?= docker compose
.PHONY: api-check api-design-check api-generate init deps browser check test build verify up down config-generate wiki-check
init: deps
	sh scripts/setup/init-config.sh
	git config --local core.hooksPath .githooks
deps:
	cd backend && uv sync --locked
	npm --prefix frontend ci
config-generate:
	backend/.venv/bin/python scripts/checks/configuration_backend.py --generate
	node frontend/scripts/check-config.mjs --generate
browser:
	npm --prefix frontend exec -- playwright install chromium
api-check:
	python3 scripts/checks/run.py api
api-design-check:
	backend/.venv/bin/python scripts/checks/api.py --design
api-generate:
	npm --prefix frontend run generate:api
	backend/.venv/bin/python -m scripts.api.frontend_errors
wiki-check:
	python3 scripts/checks/run.py wiki
check:
	python3 scripts/checks/run.py check
test:
	python3 scripts/checks/run.py test
build:
	npm --prefix frontend run build
verify: check test build
	COMPOSE="$(COMPOSE)" sh tests/e2e/verify.sh
up:
	$(COMPOSE) up --build -d
down:
	$(COMPOSE) down
