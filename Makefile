PYTHON ?= python3
VENV := .venv
VENV_PYTHON := $(VENV)/bin/python

.PHONY: setup demo cli web test clean

setup:
	$(PYTHON) -m venv $(VENV)
	$(VENV_PYTHON) -m pip install -r requirements.txt

demo: web

cli: setup
	$(VENV_PYTHON) -m mcdonalds_store.main

web: setup
	$(VENV_PYTHON) -m mcdonalds_store.web

test: setup
	$(VENV_PYTHON) -m pytest -q

clean:
	rm -rf .pytest_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
