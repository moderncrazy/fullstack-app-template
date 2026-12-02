COMPOSE ?= docker compose
.PHONY: ci test-engineering impact secret-check dependency-audit test-engineering-config test-engineering-logging test-engineering-database test-engineering-api test-engineering-lifecycle test-engineering-checkers verify-integration build-backend build-frontend engineering-check restart ps logs security-check image-scan deps-check test-check test-backend test-frontend coverage coverage-backend coverage-frontend test-integration db-check db-design-check api-check api-design-check api-generate init deps browser check test build verify up down config-generate wiki-check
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
security-check: secret-check dependency-audit
secret-check:
	sh scripts/security/secrets.sh
dependency-audit:
	python3 scripts/security/audit.py dependencies
impact:
	python3 -m scripts.ci.plan
# Shadow rollout: always execute the complete gate, independent of the plan.
ci: export SCAN_IMAGES = 1
ci: security-check verify
test-engineering: export ENGINEERING_SUITE = $(SUITE)
test-engineering:
	python3 -m scripts.ci.run_suite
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

# Isolated suite entrypoints; complete CI still runs all previous tests.
test-engineering-config:
	cd backend && .venv/bin/python -m pytest -q tests/unit/infrastructure/test_configuration.py
	cd frontend && node --experimental-strip-types --test tests/configuration.test.ts
test-engineering-logging:
	cd backend && .venv/bin/python -m pytest -q tests/unit/infrastructure/test_request_log.py tests/integration/infrastructure/test_request_parameters.py
	cd frontend && node --experimental-strip-types --test tests/parameters.test.ts tests/requestLog.test.ts
test-engineering-database:
	cd backend && .venv/bin/python -m pytest -q tests/unit/infrastructure/test_database_pool.py tests/unit/infrastructure/test_schema_contract.py tests/integration/infrastructure/test_pool_lifespan.py
test-engineering-api:
	cd backend && .venv/bin/python -m pytest -q tests/unit/infrastructure/test_api_infrastructure.py tests/integration/infrastructure/test_api_documentation.py tests/integration/infrastructure/test_api_http.py
	cd frontend && node --experimental-strip-types --test tests/apiClient.test.ts tests/contractTypes.test.ts tests/responses.test.ts
test-engineering-lifecycle:
	cd backend && .venv/bin/python -m pytest -q tests/integration/features/system/test_health.py
	cd frontend && node --experimental-strip-types --test tests/readiness.test.ts
	npm --prefix frontend run test:vitest
test-engineering-checkers:
	backend/.venv/bin/python -m unittest discover -s tests/engineering -v
	python3 scripts/checks/run.py checker-regression
	cd frontend && node --experimental-strip-types --test tests/apiPolicy.test.ts tests/configurationRules.test.ts tests/developmentRules.test.ts tests/testQualityRules.test.ts
