PYTHON ?= .venv/bin/python
PIP ?= .venv/bin/pip
PYTEST ?= .venv/bin/pytest
UVICORN ?= .venv/bin/uvicorn
CLI ?= .venv/bin/pyoop-auditor

.PHONY: install build-css watch-css check-css vendor test self-audit run

install:
	python3 -m venv .venv
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[dev]"
	npm install

build-css:
	npm run build:css

watch-css:
	npm run watch:css

check-css: build-css
	git diff --exit-code src/pyoop_auditor/web/static/css/output.css

vendor:
	npm run vendor

test:
	$(PYTEST) -v

self-audit:
	$(CLI) audit src/pyoop_auditor

run:
	$(UVICORN) pyoop_auditor.web.app:app --host 127.0.0.1 --port 8000 --reload
