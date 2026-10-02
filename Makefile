# GNU make configuration file.
# https://www.gnu.org/software/make/manual/make.html

# -----------------------------------------------------------------------------
# Tooling helpers
# -----------------------------------------------------------------------------

# Prefer the locally installed uv binary; fall back to the user-local install path.
UV ?= $(shell command -v uv 2>/dev/null || printf "%s/.local/bin/uv" "$(HOME)")

.PHONY: all clean help install update lint test validate translations.collect translations.compile

all: help ## Show the default developer help view.

clean: ## Remove local Python cache artifacts.
	find . -name '__pycache__' -exec rm -rf {} +
	find . -name '*.pyc' -exec rm -f {} +
	find . -name '*.pyo' -exec rm -f {} +
	find . -name '*~' -exec rm -f {} +
	rm -fr *.egg-info
	rm -fr .*_cache

help: ## Show this help message.
	@grep -E '^[a-zA-Z_\.-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-25s\033[0m %s\n", $$1, $$2}'

# -----------------------------------------------------------------------------
# Local development setup
# -----------------------------------------------------------------------------

install: ## Install local development tools and pre-commit hooks.
	@if ! command -v uv >/dev/null; then \
		curl -LsSf https://astral.sh/uv/install.sh | sh; \
	fi
	$(UV) sync --group dev --no-install-project
	$(UV) run pre-commit install
	$(UV) run pre-commit install --hook-type commit-msg

update: ## Update dependencies and pre-commit hook revisions.
	$(UV) lock --upgrade
	$(UV) run pre-commit autoupdate

lint: ## Run linting, formatting, and type checks.
	$(UV) run ruff check
	$(UV) run ruff format --check
	$(UV) run mypy pretix_tiqetto
	$(UV) run pre-commit run

test: ## Run unit tests.
	$(UV) run pytest

validate: lint test ## Run lint and unit tests.

# -----------------------------------------------------------------------------
# Translations
# -----------------------------------------------------------------------------

translations.collect: ## Collect translatable strings into the Spanish catalog.
	cd pretix_tiqetto && PYTHONPATH="$(CURDIR)" DJANGO_SETTINGS_MODULE=test_settings $(UV) run --project "$(CURDIR)" django-admin makemessages --locale=es

translations.compile: ## Compile translation catalogs for Django.
	cd pretix_tiqetto && PYTHONPATH="$(CURDIR)" DJANGO_SETTINGS_MODULE=test_settings $(UV) run --project "$(CURDIR)" django-admin compilemessages --locale=es
