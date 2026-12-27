// Candidate only: integrate in the verified Worker after compatibility checks.
// No production deployment or external reporting is performed.
export function withDocumentHeaders(response, { secure = true } = {}) {
  const h = new Headers(response.headers);
  const type = (h.get('content-type') || '').toLowerCase();
  if (!type.startsWith('text/html')) return response;
  if (!h.has('X-Content-Type-Options')) h.set('X-Content-Type-Options', 'nosniff');
  if (!h.has('Referrer-Policy')) h.set('Referrer-Policy', 'no-referrer');
  if (secure && !h.has('Strict-Transport-Security'))
    h.set('Strict-Transport-Security', 'max-age=31536000');
  // Do not enforce an untested CSP or break any existing embedded tools.
  // Run a compatibility audit in staging before adding frame-src/connect-src,
  // frame-ancestors or Permissions-Policy restrictions.
  return new Response(response.body, {
    status: response.status, statusText: response.statusText, headers: h
  });
}
