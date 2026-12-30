# Toolify QA — branch only

**Do not deploy this branch.** The current repository's main branch is an older static HTML page. The current public app is a separate compiled build with 1,515 catalogue entries; a reproducible source-to-build mapping has not yet been established. These files are independent QA utilities/candidates, not repairs already applied to the live app.

## Offline checks
Save the public `/api/catalog` response as a JSON fixture. Run:
```sh
cd qa
python3 -m unittest -v test_catalogue_audit.py
python3 catalogue_audit.py /path/to/catalogue.json
node --test security_headers.test.mjs
```

Catalogue validator: field structure, unique stable IDs, inputs/outputs, declared modes, AI request limits. Local entries may have null limits. Duplicate titles are warnings, not failures.

The validator does not execute tools. Independently run functional assertions for each tool with synthetic inputs; never exercise paid AI calls or real account/payment/database writes from the audit. On 2026-12-27 the catalogue passed structural checks for 1,515/1,515 entries (72 studios, 1,432 local, 82 AI, one hybrid). A real browser verified 40 distinct numerical tools with synthetic inputs and one division-by-zero error case. See functional_cases.json for inputs and observed results. Exhaustive functional and export checks remain outstanding.

For repeatability, browser_check.py replays these fixtures at a localhost test origin and blocks non-local requests. Its Python syntax and rejection of a public URL were verified; a full local run was blocked by the absent Chromium binary in the execution environment. The recorded browser results were produced independently in the cloud browser at the public site, not by this script.

## French decimal regression replay

Run `python3 -m unittest -v test_browser_check` without Chromium to verify that all numeric scenarios are registered, including the five additional average-tool cases. Each replay report uses a tool ID and a scenario name. The historic observed/status fields are documentation, not replay expectations; the five expected results are 2, 2, 1500.5, 1500.5, 1500.5. As of 2026-12-30, the fixture records 46 distinct tested tools and 5 additional scenarios for #24-1, two of which failed on the public build. Run `python3 browser_check.py http://127.0.0.1:8123` on the archived local build first (two grouped cases must reproduce the known wrong result), then on the corrected local build (all five must pass). Also verify the displayed parsed count is two, where available; the generic replay does not assert that count. Confirm the result locator/completion against the recovered UI. The fixture loader test is not a browser run. No live change.

## Candidate security header function
`security_headers.mjs` is a unit-tested candidate for HTML responses only. It preserves existing explicit policies and streaming bodies. Integrate and verify it against the real Worker and user-visible tools in an isolated environment before considering release. Do not enforce an untested CSP or embedding/media permissions change.

## Preview failure
Existing monitoring PR #1 was not deployed: Cloudflare's configured `wrangler preview` reported a missing `previews` configuration block. There is no project configuration or package manifest at that PR's observed source. Do not add a dummy config to the old HTML branch or point it at production resources just to get a green preview. Recover the actual application sources, pin the existing CLI version, then follow the official [Preview documentation](https://developers.cloudflare.com/workers/previews/configuration/) and test isolated bindings. No deploy/merge without the project owner's explicit approval.

### PDF merge replay (offline only)

Install compatible Playwright (including a Chromium browser) and pypdf in a test environment. Serve the preserved Rubis public build over a local loopback-only HTTP server (e.g. `python -m http.server 8123 --bind 127.0.0.1 --directory /path/to/snapshot`). Ensure the snapshot includes its own assets; do not serve an unrelated checkout or point at production. Run:

```sh
python -m unittest -v test_pdf_export_check
python pdf_export_check.py http://127.0.0.1:8123
```

The fixture checks the four expected page dimensions and order using a separate PDF parser. It sets two synthetic files through the actual tool input, waits for all four page labels and captures the real download. Only loopback GET/HEAD are allowed by the browser request handler; WebSockets and service workers are blocked. For a strict offline environment, also block network egress outside loopback at the OS level. The check is not a live-service test; no credentials or real files are required. Five parser/guard unit tests passed 2026-12-29; the local browser replay was blocked because the installed Chromium launcher has no browser executable. No PDF merge pass is claimed yet.
