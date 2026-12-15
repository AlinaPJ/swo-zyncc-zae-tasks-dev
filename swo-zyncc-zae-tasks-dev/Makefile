.PHONY: test
test: coveragetest linttest

# Default to enable regression tests and database tests
skip_database ?= false
skip_regression ?= false

# Database backend under test: legacy (taskrunner.database) or package (zae_database)
backend ?= legacy
use_zae_database := $(if $(filter package,$(backend)),true,false)

.PHONY: coveragetest
coveragetest:
	# Run unit tests
	SKIP_DATABASE_TESTS=$(skip_database) \
	SKIP_REGRESSION_TESTS=$(skip_regression) \
	DATABASE_NAME=testing \
	USE_ZAE_DATABASE=$(use_zae_database) \
	PYTHONPATH=/taskrunner:${PYTHONPATH} \
	COVERAGE_CORE=sysmon \
	coverage run -m unittest --durations=15 --catch $(tests)

.PHONY: unittests
unittests:
	# Run unit tests
	SKIP_DATABASE_TESTS=$(skip_database) \
	SKIP_REGRESSION_TESTS=$(skip_regression) \
	DATABASE_NAME=testing \
	USE_ZAE_DATABASE=$(use_zae_database) \
	PYTHONPATH=/taskrunner:${PYTHONPATH} \
	python -m unittest --durations=15 --catch $(tests)

.PHONY: linttest
linttest:
	# Check syntax and style
	ruff check .
	ruff format --check --diff .
	typos .

.PHONY: lintfix
lintfix:
	# Fix syntax and style
	ruff format .
	ruff check --fix-only .
	ruff format .
	ruff check --fix-only .

##
# These targets are to be used by GitHub Actions
##

.PHONY: install-actions
install-actions:
	$(eval PIP_INDEX_URL := https://$(ARTIFACTORY_USER):$(ARTIFACTORY_PASSWORD)@artifactory.swospi.softwareone.com/repository/zyncc-pypi-virtual/simple)
	pip install --upgrade uv
	uv pip install --system --index-url $(PIP_INDEX_URL) -r deps/private/requirements-private.txt
