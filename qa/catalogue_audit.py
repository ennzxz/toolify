#!/usr/bin/env python3
"""Offline structural audit of a Toolify catalogue snapshot; no network, writes or AI calls."""
import argparse
import collections
import json
from pathlib import Path

MODES = {"Local", "Workers AI", "Hybride"}


def audit(data):
    if not isinstance(data, list):
        return {"entries": 0, "valid": 0, "errors": [{"id": None, "issues": ["Expected a JSON array"]}]}
    ids = collections.Counter()
    titles, modes, studios = collections.Counter(), collections.Counter(), collections.Counter()
    errors = []
    for i, item in enumerate(data):
        problems = []
        if not isinstance(item, dict):
            errors.append({"id": None, "index": i, "issues": ["Entry must be an object"]})
            continue
        for field in ("id", "title", "category", "description", "mode", "status"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                problems.append("Missing/invalid " + field)
        ident = item.get("id")
        if isinstance(ident, str) and ident:
            ids[ident] += 1
        if type(item.get("version")) is not int or item["version"] < 1:
            problems.append("Invalid version")
        mode = item.get("mode")
        if not isinstance(mode, str) or mode not in MODES:
            problems.append("Unknown mode")
        for field in ("keywords", "permissions", "actions"):
            value = item.get(field)
            if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                problems.append("Invalid " + field)
        limits = item.get("limits")
        if limits is None and item.get("mode") == "Local" and "limits" in item:
            pass  # Local tools can omit explicit quotas.
        elif not isinstance(limits, dict):
            problems.append("Invalid limits")
        elif isinstance(mode, str) and mode in {"Workers AI", "Hybride"}:
            if type(limits.get("sharedRequests")) is not int or limits["sharedRequests"] <= 0:
                problems.append("Missing/invalid sharedRequests")
        for field in ("inputs", "outputs"):
            specs = item.get(field)
            if not isinstance(specs, list):
                problems.append("Invalid " + field)
                continue
            seen = set()
            for spec in specs:
                if not isinstance(spec, dict):
                    problems.append("Invalid " + field + " spec")
                    continue
                sid = spec.get("id")
                if not isinstance(sid, str) or not sid.strip():
                    problems.append("Missing " + field + " id")
                elif sid in seen:
                    problems.append("Duplicate " + field + " id")
                else:
                    seen.add(sid)
                if not isinstance(spec.get("type"), str) or not spec["type"].strip():
                    problems.append("Missing " + field + " type")
        if problems:
            errors.append({"id": ident if isinstance(ident, str) else None, "index": i, "issues": problems})
        for ctr, key in [(titles, "title"), (modes, "mode"), (studios, "category")]:
            val = item.get(key)
            if isinstance(val, str): ctr[val] += 1
    duplicate_ids = sorted(k for k, n in ids.items() if n > 1)
    if duplicate_ids:
        for i, item in enumerate(data):
            if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"] in duplicate_ids:
                existing = next((e for e in errors if e.get("index") == i), None)
                if existing: existing["issues"].append("Duplicate id")
                else: errors.append({"id": item["id"], "index": i, "issues": ["Duplicate id"]})
    return {"entries": len(data), "valid": len(data) - len(errors),
            "unique_ids": len(ids), "studios": len(studios), "modes": dict(modes),
            "duplicate_titles": {k: v for k, v in titles.items() if v > 1},
            "errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, help="Local JSON file, e.g. saved /api/catalog response")
    args = parser.parse_args()
    data = json.loads(args.snapshot.read_text(encoding="utf-8"))
    report = audit(data)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
