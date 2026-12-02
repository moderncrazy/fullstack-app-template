COMPOSE ?= docker compose
.PHONY: verify-integration build-backend build-frontend engineering-check restart ps logs security-check image-scan deps-check test-check test-backend test-frontend coverage coverage-backend coverage-frontend test-integration db-check db-design-check api-check api-design-check api-generate init deps browser check test build verify up down config-generate wiki-check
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
db-design-check:
	backend/.venv/bin/python scripts/checks/contracts.py design
db-check:
	backend/.venv/bin/python scripts/checks/contracts.py schema
wiki-check:
	python3 scripts/checks/run.py wiki
test-check:
	python3 scripts/checks/run.py test-check
deps-check:
	backend/.venv/bin/python scripts/checks/toolchain.py
	cd backend && uv lock --check --offline
security-check:
	sh scripts/security/secrets.sh
	python3 scripts/security/audit.py dependencies
image-scan:
	python3 scripts/security/audit.py images $(IMAGES)
engineering-check: deps-check
	backend/.venv/bin/python scripts/checks/engineering.py
	backend/.venv/bin/python -m unittest discover -s tests/engineering -v
check: engineering-check
	python3 scripts/checks/run.py check
test:
	python3 scripts/checks/run.py test
test-backend:
	python3 scripts/checks/run.py test-backend
test-frontend:
	python3 scripts/checks/run.py test-frontend
coverage: coverage-backend coverage-frontend
coverage-backend:
	cd backend && .venv/bin/python -m pytest --cov=app --cov-branch --cov-report=term-missing --cov-report=html:coverage -q
coverage-frontend:
	npm --prefix frontend run coverage
test-integration:
	COMPOSE="$(COMPOSE)" sh tests/e2e/integration.sh
build: build-backend build-frontend
build-backend:
	$(COMPOSE) build backend
build-frontend:
	$(COMPOSE) build frontend
# The isolated integration entry builds and verifies the production images once.
verify: check test verify-integration
verify-integration:
	COMPOSE="$(COMPOSE)" sh tests/e2e/verify.sh
up:
	COMPOSE="$(COMPOSE)" sh scripts/setup/up.sh
down:
	$(COMPOSE) down
restart:
	$(COMPOSE) restart $(SERVICES)
ps:
	$(COMPOSE) ps
logs:
	$(COMPOSE) logs -f $(SERVICES)
