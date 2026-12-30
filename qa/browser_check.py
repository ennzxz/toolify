#!/usr/bin/env python3
"""Replay deterministic fixtures on a local Toolify test server only.

Requires playwright with Chromium installed. No public-site, billing or AI traffic.
"""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse
def numeric_cases(fixture):
    """Keep replay assertions separate from historical live observations."""
    keys = ("id", "title", "fields", "button", "expected", "tolerance")
    baseline = {}
    replay = []
    identities = set()

    def add(case, scenario):
        item = {key: case[key] for key in keys}
        item["scenario"] = scenario
        identity = (item["id"], scenario)
        if not scenario or identity in identities:
            raise ValueError(f"Missing or duplicate numeric scenario: {identity}")
        if item["tolerance"] <= 0:
            raise ValueError(f"Invalid numeric tolerance: {identity}")
        identities.add(identity)
        replay.append(item)

    for case in fixture["cases"]:
        add(case, "baseline")
        baseline[case["id"]] = case

    # Required section: never silently skip the French-decimal regressions.
    for case in fixture["additional_scenarios"]:
        parent = baseline.get(case["id"])
        if parent is None or parent["title"] != case["title"]:
            raise ValueError(f"No matching base fixture: {case['id']}")
        add({**case, "button": parent["button"], "tolerance": parent["tolerance"]},
            case["scenario"])
    return replay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Local staging URL, e.g. http://127.0.0.1:8000")
    args = parser.parse_args()
    base = args.url.rstrip("/")
    u = urlparse(base)
    if u.scheme not in ("http", "https") or u.hostname not in ("127.0.0.1", "localhost", "::1") or u.username or u.password or u.path or u.query or u.fragment:
        parser.error("Use a local origin only.")
    fixture = json.loads((Path(__file__).parent / "functional_cases.json").read_text(encoding="utf-8"))
    cases = numeric_cases(fixture)
    from playwright.sync_api import sync_playwright
    out = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width":375,"height":812}, service_workers="block")
        ctx.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") and route.request.method in ("GET","HEAD") else route.abort())
        page = ctx.new_page()
        for case in cases:
            try:
                page.goto(base + "/#" + case["id"], timeout=10000)
                page.get_by_role("heading", name=case["title"], exact=True).wait_for(timeout=5000)
                for label, value in case["fields"].items():
                    page.get_by_role("textbox", name=label, exact=True).fill(value,timeout=5000)
                page.get_by_role("button", name=case["button"], exact=True).click(timeout=5000)
                result = page.locator("main strong").first.inner_text(timeout=5000)
                actual = float(re.sub(r"[\s\u202f]", "", result).replace(",", "."))
                ok = abs(actual - case["expected"]) < case["tolerance"]
                overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
                out.append({"id":case["id"], "scenario":case["scenario"], "expected":case["expected"], "actual":actual, "pass":ok, "horizontal_overflow":overflow})
            except Exception as exc:
                out.append({"id":case["id"], "scenario":case["scenario"], "pass":False, "error":str(exc)[:250]})
        for case in fixture["error_cases"]:
            try:
                page.goto(base + "/#" + case["id"], timeout=10000)
                for label, value in case["fields"].items():
                    page.get_by_role("textbox", name=label,exact=True).fill(value,timeout=5000)
                page.get_by_role("button",name="Calculer →",exact=True).click(timeout=5000)
                message=page.get_by_role("alert").inner_text(timeout=5000)
                out.append({"id":case["id"],"error_case":True,"pass":case["observed"] in message})
            except Exception as exc:
                out.append({"id":case["id"],"error_case":True,"pass":False,"error":str(exc)[:250]})
        browser.close()
    print(json.dumps(out,ensure_ascii=False,indent=2))
    return 0 if all(x.get("pass") and not x.get("horizontal_overflow") for x in out) else 1

if __name__ == "__main__":
    raise SystemExit(main())
