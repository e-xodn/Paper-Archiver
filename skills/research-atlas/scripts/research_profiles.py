"""Profile contract shared by the PI writer and offline Atlas reader (data-only registry)."""
from functools import lru_cache
from pathlib import Path
import re

import yaml

LEGACY = "autonomous-driving@0.2.0"
DEFAULT = "general@1.0.0"
SCHEMAS = {"0.2.0": "metadata.schema.json", "0.3.0": "metadata-0.3.schema.json"}


@lru_cache(maxsize=8)
def registry(refs):
    """Read only skill-owned resources, never paths supplied by paper metadata."""
    refs = Path(refs)
    profiles = yaml.safe_load((refs / "profiles.yaml").read_text(encoding="utf-8"))
    tax = yaml.safe_load((refs / "taxonomy.yaml").read_text(encoding="utf-8"))
    if tax["taxonomy_version"] != "0.2.0":
        raise ValueError("Unsupported legacy taxonomy version")
    axes = profiles[LEGACY]["axes"]
    axes["fields"]["terms"] = {k: v["label_ko"] for k, v in tax["areas"].items()}
    topics = {}
    for area, item in tax["areas"].items():
        topics.update({f"{area}.{k}": v for k, v in item.get("topics", {}).items()})
        for group, spec in item.get("groups", {}).items():
            topics.update({f"{area}.{group}.{k}": v for k, v in spec["topics"].items()})
    axes["topics"]["terms"] = topics
    for k in ("modalities", "paradigms", "environments"):
        axes[k]["terms"] = tax[k]
    for key, profile in profiles.items():
        axes = profile["axes"]
        if not re.fullmatch(r"[a-z][a-z0-9_-]*@[0-9]+[.][0-9]+[.][0-9]+", key):
            raise ValueError(f"Invalid profile key: {key}")
        if profile["topic_axis"] not in axes or profile["lane_axis"] not in axes:
            raise ValueError(f"Undefined navigation axis: {key}")
        for axis, spec in axes.items():
            if not re.fullmatch(r"[a-z][a-z0-9_]*", axis) or not isinstance(spec["label"], str):
                raise ValueError(f"Invalid profile axis: {key}/{axis}")
            if "terms" in spec and not all(isinstance(k,str) and isinstance(v,str)
                                           for k,v in spec["terms"].items()):
                raise ValueError(f"Invalid terms: {key}/{axis}")
    return profiles


def assignments(meta, profiles):
    version, c = meta["schema_version"], meta["classification"]
    if version == "0.2.0":
        groups = {LEGACY: {k: c[k] for k in profiles[LEGACY]["axes"]}}
    elif version == "0.3.0":
        groups = c["profiles"]
    else:
        raise ValueError(f"Unsupported metadata version: {version}")
    for key, values in groups.items():
        if key not in profiles:
            raise ValueError(f"Unknown profile/version: {key}")
        axes = profiles[key]["axes"]
        for axis, terms in values.items():
            if axis not in axes:
                raise ValueError(f"Unknown axis: {key}/{axis}")
            allowed = axes[axis].get("terms")
            if allowed is not None and any(term not in allowed for term in terms):
                raise ValueError(f"Unknown controlled term: {key}/{axis}")
        if key == LEGACY and any(t.split(".")[0] not in values.get("fields", [])
                                 for t in values.get("topics", [])):
            raise ValueError("Topic requires its parent field")
    return groups
