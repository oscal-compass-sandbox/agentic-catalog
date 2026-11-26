#!/usr/bin/env python3
"""Convert the CNCF agentic controls CSV into an OSCAL 1.2.1 catalog.

Reads settings from metadata.yml at the repository root and writes the
catalog to the trestle workspace (trestle.ws/catalogs/cncf/catalog.json).

By default a new catalog UUID is generated. With --rebuild the UUID of the
existing catalog is kept.

Mapping:
  Category                      -> group (id generated from title)
  Subcategory                   -> subgroup of its Category (id generated)
  Control ID                    -> control id
  Title                         -> control title
  Description                   -> control statement part
  Lifecycle Phase + Also Applies To Phase(s)
                                -> one "lifecycle-phases" property (merged)
Other CSV columns are ignored.
"""

import argparse
import csv
import datetime as dt
import json
import pathlib
import re
import sys
import uuid

import yaml

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
METADATA_FILE = REPO_ROOT / "metadata.yml"
PHASE_SPLIT = re.compile(r"[;,]")


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if not slug:
        raise ValueError(f"Cannot derive an ID from empty value: {text!r}")
    return slug


class IdRegistry:
    """Generates unique OSCAL IDs and fails loudly on collisions."""

    def __init__(self) -> None:
        self._used: dict[str, str] = {}

    def claim(self, candidate: str, source: str) -> str:
        if candidate in self._used and self._used[candidate] != source:
            raise ValueError(
                f"Generated ID {candidate!r} collides for {source!r} and "
                f"{self._used[candidate]!r}"
            )
        self._used[candidate] = source
        return candidate


def merge_lifecycle_phases(lifecycle: str, also_applies: str) -> list[str]:
    phases: list[str] = []
    for raw in (lifecycle, also_applies):
        for part in PHASE_SPLIT.split(raw or ""):
            phase = part.strip()
            if phase and phase not in phases:
                phases.append(phase)
    return phases


def load_metadata() -> dict:
    with METADATA_FILE.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def existing_catalog_uuid(path: pathlib.Path) -> str:
    if not path.exists():
        raise SystemExit(f"--rebuild requires an existing catalog at {path}")
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)["catalog"]["uuid"]


def build_catalog(config: dict, catalog_uuid: str) -> dict:
    csv_path = REPO_ROOT / config["input"]["csv"]
    columns = config["columns"]
    property_name = config["property"]["name"]
    property_ns = config["property"]["ns"]
    catalog_meta = config["catalog"]

    group_ids = IdRegistry()
    groups: dict[str, dict] = {}
    subgroups: dict[tuple[str, str], dict] = {}

    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            category = row[columns["category"]].strip()
            subcategory = row[columns["subcategory"]].strip()
            if not category or not subcategory:
                raise ValueError(
                    f"Control {row[columns['control-id']]!r} is missing a "
                    "category or subcategory"
                )

            if category not in groups:
                group_id = group_ids.claim(slugify(category), category)
                groups[category] = {
                    "id": group_id,
                    "title": category,
                    "groups": [],
                }

            sub_key = (category, subcategory)
            if sub_key not in subgroups:
                sub_id = group_ids.claim(
                    f"{groups[category]['id']}--{slugify(subcategory)}",
                    f"{category} / {subcategory}",
                )
                subgroup = {"id": sub_id, "title": subcategory, "controls": []}
                subgroups[sub_key] = subgroup
                groups[category]["groups"].append(subgroup)

            control = {
                "id": row[columns["control-id"]].strip(),
                "title": row[columns["title"]].strip(),
                "parts": [
                    {
                        "id": f"{row[columns['control-id']].strip()}_smt",
                        "name": "statement",
                        "prose": row[columns["statement"]].strip(),
                    }
                ],
            }

            phases = merge_lifecycle_phases(
                row[columns["lifecycle-phase"]],
                row[columns["also-applies-to-phase"]],
            )
            if phases:
                control["props"] = [
                    {
                        "name": property_name,
                        "ns": property_ns,
                        "value": ", ".join(phases),
                    }
                ]

            subgroups[sub_key]["controls"].append(control)

    return {
        "catalog": {
            "uuid": catalog_uuid,
            "metadata": {
                "title": catalog_meta["title"],
                "last-modified": dt.datetime.now(dt.timezone.utc).strftime(
                    "%Y-%m-%dT%H:%M:%SZ"
                ),
                "version": catalog_meta["version"],
                "oscal-version": str(catalog_meta["oscal-version"]),
            },
            "groups": list(groups.values()),
        }
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="keep the UUID of the existing catalog instead of generating one",
    )
    args = parser.parse_args()

    config = load_metadata()
    output = REPO_ROOT / config["output"]["catalog"]
    catalog_uuid = (
        existing_catalog_uuid(output) if args.rebuild else str(uuid.uuid4())
    )
    catalog = build_catalog(config, catalog_uuid)

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        json.dump(catalog, handle, indent=2, ensure_ascii=False)
        handle.write("\n")

    control_count = sum(
        len(sub["controls"])
        for group in catalog["catalog"]["groups"]
        for sub in group["groups"]
    )
    print(
        f"Wrote {output.relative_to(REPO_ROOT)}: "
        f"{len(catalog['catalog']['groups'])} groups, {control_count} controls"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
