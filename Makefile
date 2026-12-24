COMPOSE ?= docker compose
.PHONY: architecture-check test-architecture-checkers ci-static test-classification test-business ci test-engineering impact secret-check dependency-audit test-engineering-config test-engineering-logging test-engineering-database test-engineering-api test-engineering-lifecycle test-engineering-checkers verify-integration build-backend build-frontend engineering-check restart ps logs security-check image-scan deps-check test-check test-backend test-frontend coverage coverage-backend coverage-frontend test-integration db-check db-design-check db-sql-check api-check api-design-check api-generate init deps browser check test build verify up down config-generate wiki-check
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
db-sql-check:
	backend/.venv/bin/python scripts/checks/contracts.py syntax
architecture-check:
	python3 scripts/checks/architecture_doc_check.py
test-architecture-checkers:
	python3 -m unittest discover -s tests/architecture -v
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
# Local checks only. CI additionally runs dependency audits and isolated integration.
.PHONY: quality-gate test-cli
# Keep both pre-merge and post-merge checks aligned with backend/uv.lock.
quality-gate: export UV_DEFAULT_INDEX := https://pypi.org/simple
quality-gate: deps
	$(MAKE) test-cli
	$(MAKE) impact
	$(MAKE) db-sql-check
	python3 -m scripts.ci.execute quality
	python3 -m scripts.ci.execute application
	$(MAKE) secret-check
	$(MAKE) test-check
	$(MAKE) test

test-cli:
	@if test -d tests/cli; then \
	  python3 -c 'import sys, unittest; suite = unittest.defaultTestLoader.discover("tests/cli"); suite.countTestCases() or sys.exit("tests/cli contains no tests"); sys.exit(not unittest.TextTestRunner().run(suite).wasSuccessful())'; \
	fi

impact:
	python3 -m scripts.ci.plan
ci:
	python3 -m scripts.ci.execute all
test-engineering: export ENGINEERING_SUITE = $(SUITE)
test-engineering:
	python3 -m scripts.ci.run_suite
image-scan:
	python3 scripts/security/audit.py images $(IMAGES)
engineering-check: deps-check
	backend/.venv/bin/python scripts/checks/engineering.py
	backend/.venv/bin/python -m unittest discover -s tests/engineering -v
	$(MAKE) test-classification
check: engineering-check
	python3 scripts/checks/run.py check
# The regular CI static gate excludes only separately classified checker regressions.
ci-static: deps-check
	backend/.venv/bin/python scripts/checks/engineering.py
	$(MAKE) test-classification
	python3 scripts/checks/run.py static-quality
test-classification:
	backend/.venv/bin/python -m scripts.ci.classification
test-business:
	backend/.venv/bin/python -m scripts.ci.classification --business
	python3 -m scripts.ci.frontend_groups business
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
.PHONY: health-check
health-check:
	python3 scripts/setup/health_check.py $(COMPOSE)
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
	cd backend && .venv/bin/python -m pytest -q -m "eng_configuration and not real_resources"
	python3 -m scripts.ci.frontend_groups configuration
test-engineering-logging:
	cd backend && .venv/bin/python -m pytest -q -m "eng_logging and not real_resources"
	python3 -m scripts.ci.frontend_groups logging
test-engineering-database:
	cd backend && .venv/bin/python -m pytest -q -m "eng_database and not real_resources"
test-engineering-api:
	cd backend && .venv/bin/python -m pytest -q -m "eng_api and not real_resources"
	python3 -m scripts.ci.frontend_groups api
test-engineering-lifecycle:
	cd backend && .venv/bin/python -m pytest -q -m "eng_lifecycle and not real_resources"
	python3 -m scripts.ci.frontend_groups lifecycle
test-engineering-checkers:
	backend/.venv/bin/python -m unittest discover -s tests/engineering -v
	python3 scripts/checks/run.py checker-regression
	python3 -m scripts.ci.frontend_groups checkers

.PHONY: test-case-check test-case-coverage
test-case-check:
	backend/.venv/bin/python scripts/checks/test_cases.py
test-case-coverage:
	backend/.venv/bin/python scripts/test_cases/query.py coverage
