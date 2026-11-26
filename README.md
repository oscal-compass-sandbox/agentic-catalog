# cncf-catalog

An OSCAL 1.2.1 catalog of the **Agentic AI controls framework**, generated from the CNCF agentic controls CSV and validated with [compliance-trestle](https://github.com/oscal-compass/compliance-trestle).

## Catalog

The generated catalog is [`trestle.ws/catalogs/cncf/catalog.json`](trestle.ws/catalogs/cncf/catalog.json).

It contains 155 controls in 9 groups and 38 subgroups. Each control has a lifecycle-phases property (Day 0, Day 1, Day 2).

![Catalog statistics](docs/catalog-stats.png)

## Source data

| File | Purpose |
| --- | --- |
| `data/cncf_cloud_native_agentic_controls_catalog_merged.csv` | Source controls |
| `metadata.yml` | Catalog title, version, input/output paths, column mapping |

Mapping from the CSV:

- **Category** becomes a group, and **Subcategory** becomes a subgroup of its category. Their IDs are generated from the titles.
- **Control ID**, **Title**, and **Description** become the control `id`, `title`, and `statement` part.
- **Lifecycle Phase** and **Also Applies To Phase(s)** are merged into one `lifecycle-phases` property, comma-separated and de-duplicated.
- All other columns are ignored.

## Requirements

- [uv](https://docs.astral.sh/uv/)
- Python 3.14 (`python3.14` on `PATH`)
- GNU make

The Makefile creates `.venv/` and installs `requirements.txt` when needed. `.venv/` is git-ignored.

## Makefile

| Target | What it does |
| --- | --- |
| `make` / `make all` | Builds the catalog, validates it with trestle, and renders the statistics graph |
| `make venv` | Creates `.venv/` and installs `requirements.txt` if missing |
| `make catalog` | Generates `trestle.ws/catalogs/cncf/catalog.json` from the CSV |
| `make validate` | Runs `trestle validate` on the catalog |
| `make stats` | Renders `docs/catalog-stats.png` |
| `make clean` | Removes the generated catalog and graph |

Options:

- `make REBUILD=1` (or `make catalog REBUILD=1`) keeps the UUID of the existing catalog. Without it, each build generates a new UUID.
- `make PYTHON=python3.14` selects the interpreter used to create `.venv`. The default is `python3.14`.

You can also run the converter directly: `.venv/bin/python python/build_catalog.py [--rebuild]`.

## Outputs

| Path | Description |
| --- | --- |
| `trestle.ws/` | Trestle workspace |
| `trestle.ws/catalogs/cncf/catalog.json` | The OSCAL 1.2.1 catalog |
| `docs/catalog-stats.png` | Graph of controls per group, per lifecycle phase, and per phase combination |
| `.venv/` | Python virtual environment (git-ignored) |

## Scripts

- `python/build_catalog.py`: converts the CSV to the OSCAL catalog.
- `python/catalog_stats.py`: renders the statistics graph from the catalog.
