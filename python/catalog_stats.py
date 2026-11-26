#!/usr/bin/env python3
"""Render a statistics graph for the generated OSCAL catalog.

Reads trestle.ws/catalogs/cncf/catalog.json and writes docs/catalog-stats.png.
The figure has three panels: controls per group, controls per lifecycle
phase, and the number of controls carrying each lifecycle-phase combination.
"""

import collections
import json
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
CATALOG = REPO_ROOT / "trestle.ws/catalogs/cncf/catalog.json"
OUTPUT = REPO_ROOT / "docs/catalog-stats.png"
PROPERTY = "lifecycle-phases"


def load_controls(path: pathlib.Path) -> list[tuple[str, dict]]:
    catalog = json.loads(path.read_text(encoding="utf-8"))["catalog"]
    return [
        (group["title"], control)
        for group in catalog["groups"]
        for subgroup in group["groups"]
        for control in subgroup["controls"]
    ]


def phases_of(control: dict) -> str:
    for prop in control.get("props", []):
        if prop["name"] == PROPERTY:
            return prop["value"]
    return ""


def main() -> int:
    controls = load_controls(CATALOG)

    per_group = collections.Counter(title for title, _ in controls)
    per_phase = collections.Counter(
        phase.strip()
        for _, control in controls
        for phase in phases_of(control).split(",")
        if phase.strip()
    )
    combos = collections.Counter(
        ", ".join(sorted(set(p.strip() for p in phases_of(c).split(",")))) for _, c in controls
    )

    fig, axes = plt.subplots(3, 1, figsize=(10, 15))
    fig.suptitle(
        f"Agentic AI controls framework: {len(controls)} controls",
        fontsize=14,
        fontweight="bold",
    )

    groups = per_group.most_common()
    axes[0].barh([g for g, _ in groups][::-1], [n for _, n in groups][::-1], color="#3b82d4")
    axes[0].set_title("Controls per group")
    axes[0].set_xlabel("Controls")

    phases = sorted(per_phase)
    axes[1].bar(phases, [per_phase[p] for p in phases], color="#7c5cd8")
    axes[1].set_title("Controls tagged per lifecycle phase (a control can have several)")
    axes[1].set_ylabel("Controls")

    combo_items = combos.most_common()
    labels = [c if c else "(none)" for c, _ in combo_items]
    axes[2].barh(labels[::-1], [n for _, n in combo_items][::-1], color="#3b82d4")
    axes[2].set_title("Controls per lifecycle-phase combination")
    axes[2].set_xlabel("Controls")

    fig.tight_layout(rect=(0, 0, 1, 0.97))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT, dpi=120)
    print(f"Wrote {OUTPUT.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
