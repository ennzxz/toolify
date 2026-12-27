import test from 'node:test';
import assert from 'node:assert/strict';
import { withDocumentHeaders } from './security_headers.mjs';

test('adds baseline headers without changing body or status', async () => {
  const out = withDocumentHeaders(new Response('<p>Toolify</p>', {
    status: 201, headers: {'Content-Type': 'text/html; charset=utf-8','Cache-Control':'public'}
  }));
  assert.equal(out.status, 201);
  assert.equal(await out.text(), '<p>Toolify</p>');
  assert.equal(out.headers.get('x-content-type-options'), 'nosniff');
  assert.equal(out.headers.get('referrer-policy'), 'no-referrer');
  assert.equal(out.headers.get('strict-transport-security'), 'max-age=31536000');
  assert.equal(out.headers.get('cache-control'), 'public');
});
test('preserves explicit existing security policy', () => {
  const out = withDocumentHeaders(new Response('', {headers:{'Content-Type':'text/html','Referrer-Policy':'same-origin','Content-Security-Policy':"default-src 'self'"}}));
  assert.equal(out.headers.get('referrer-policy'), 'same-origin');
  assert.equal(out.headers.get('content-security-policy'), "default-src 'self'");
});
test('does not alter a JSON or download response', () => {
  const src = new Response('{}', {headers:{'Content-Type':'application/json'}});
  assert.equal(withDocumentHeaders(src),src);
});
test('does not add HSTS to an insecure local preview', () => {
  const src = new Response('', {headers:{'Content-Type':'text/html'}});
  assert.equal(withDocumentHeaders(src,{secure:false}).headers.get('strict-transport-security'),null);
});
