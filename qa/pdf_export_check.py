#!/usr/bin/env python3
"""Offline-only Rubis PDF merge replay; synthetic input, independent output parser."""
import argparse
import io
import json
from pathlib import Path
import tempfile
from urllib.parse import urlparse
from pypdf import PdfReader, PdfWriter

EXPECTED = [(300, 600), (320, 600), (340, 600), (360, 600)]


def fixture(widths):
    writer = PdfWriter()
    for width in widths:
        writer.add_blank_page(width=width, height=600)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def page_sizes(data):
    with io.BytesIO(data) as stream:
        reader = PdfReader(stream, strict=True)
        return [(float(p.mediabox.width), float(p.mediabox.height)) for p in reader.pages]


def verify(data, expected=EXPECTED):
    actual = page_sizes(data)
    if actual != expected:
        raise ValueError(f'Unexpected page dimensions or order: {actual} (expected {expected})')
    return actual


def origin(value):
    base = value.rstrip('/')
    u = urlparse(base)
    if (u.scheme != 'http' or u.hostname != '127.0.0.1' or u.username or u.password
            or u.path or u.params or u.query or u.fragment or u.port is None):
        raise ValueError('Use a numeric loopback HTTP origin with an explicit port only.')
    return base


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url', help='Local snapshot origin, e.g. http://127.0.0.1:8000')
    parser.add_argument('--chromium', help='Optional installed Chromium executable')
    args = parser.parse_args()
    try:
        base = origin(args.url)
    except ValueError as exc:
        parser.error(str(exc))
    from playwright.sync_api import sync_playwright
    blocked = []
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        kwargs = {'headless': True}
        if args.chromium:
            kwargs['executable_path'] = args.chromium
        browser = pw.chromium.launch(**kwargs)
        try:
            ctx = browser.new_context(accept_downloads=True, service_workers='block', viewport={'width': 375, 'height': 812})
            def restrict(route):
                request = route.request
                if request.url.startswith(base + '/') and request.method in ('GET', 'HEAD'):
                    route.continue_()
                else:
                    blocked.append((request.method, urlparse(request.url).netloc))
                    route.abort()
            ctx.route('**/*', restrict)
            # Refuse WebSocket traffic rather than allowing an outbound path.
            ctx.route_web_socket('**/*', lambda ws: ws.close())
            page = ctx.new_page()
            page.goto(base + '/#7-2', wait_until='domcontentloaded', timeout=15000)
            page.get_by_role('heading', name='Fusionneur PDF', exact=True).wait_for(timeout=10000)
            upload = page.locator('input[type=file]')
            upload.wait_for(state='attached', timeout=10000)
            upload.set_input_files([
                {'name':'A.pdf','mimeType':'application/pdf','buffer':fixture([300,320])},
                {'name':'B.pdf','mimeType':'application/pdf','buffer':fixture([340,360])},
            ], timeout=10000)
            for i, marker in enumerate(('A.pdf · p. 1','A.pdf · p. 2','B.pdf · p. 1','B.pdf · p. 2'), start=1):
                page.get_by_role('button', name=f'{i}. {marker}', exact=True).wait_for(timeout=15000)
            export = page.get_by_role('button', name='Exporter PDF', exact=True)
            with page.expect_download(timeout=20000) as ready:
                export.click(timeout=10000)
            result = ready.value
            out = Path(temp) / 'merge.pdf'
            result.save_as(str(out))
            sizes = verify(out.read_bytes())
            print(json.dumps({'scope':'offline snapshot only','id':'7-2','passed':True,'sizes':sizes,'blocked_request_count':len(blocked)},indent=2))
        finally:
            browser.close()


if __name__ == '__main__':
    main()
