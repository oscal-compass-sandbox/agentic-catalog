PYTHON       ?= python3.14
REBUILD      ?=
VENV         := .venv
VENV_PY      := $(VENV)/bin/python
TRESTLE      := $(VENV)/bin/trestle
TRESTLE_ROOT := $(CURDIR)/trestle.ws
CATALOG      := trestle.ws/catalogs/cncf/catalog.json

.PHONY: all venv catalog validate stats clean

all: catalog validate stats

$(VENV_PY):
	uv venv --python $(PYTHON) $(VENV)

$(VENV)/.installed: requirements.txt | $(VENV_PY)
	uv pip install --python $(VENV_PY) -r requirements.txt
	@touch $@

venv: $(VENV)/.installed

catalog: venv
	$(VENV_PY) python/build_catalog.py $(if $(REBUILD),--rebuild)

validate: catalog
	$(TRESTLE) validate -f catalogs/cncf/catalog.json --trestle-root $(TRESTLE_ROOT)

stats: catalog
	$(VENV_PY) python/catalog_stats.py

clean:
	rm -f $(CATALOG) docs/catalog-stats.png
