(() => {
  'use strict';
  if (!window.Sentry || location.protocol !== 'https:' || window.chrome?.webview) return;
  const test = location.hostname === 'localhost';
  const site = 'Toolify Web';
  // Keep only code locations, never URLs, error messages, DOM text or user input.
  function scrub(event) {
    const trace = event.contexts?.trace;
    const clean = {
      event_id: event.event_id, timestamp: event.timestamp, platform: 'javascript',
      environment: test ? 'development' : 'production',
      contexts: trace ? {trace: {trace_id: trace.trace_id, span_id: trace.span_id,
        op: event.type === 'transaction' ? 'pageload' : 'error'}} : {}
    };
    if (event.type === 'transaction') {
      return {...clean, type: 'transaction', transaction: site + ' page',
        start_timestamp: event.start_timestamp, spans: [], measurements: event.measurements};
    }
    const error = event.exception?.values?.at(-1);
    if (!error) return null;
    const type = /^(Type|Range|Syntax|Reference|URI|Eval)?Error$/.test(error.type) ? error.type : 'Error';
    const frames = [];
    for (const f of error.stacktrace?.frames || []) {
      try {
        const url = new URL(f.filename);
        if (url.origin !== location.origin) continue;
        const filename = /^\/[a-z0-9_-]+\.js$/i.test(url.pathname) ? url.pathname : '/index.html';
        frames.push({filename, lineno: f.lineno, colno: f.colno, in_app: true});
      } catch { /* omit unknown origins */ }
    }
    return {...clean, level: 'error', exception: {values: [{type,
      value: site + ' — ' + type, stacktrace: {frames}}]}};
  }
  Sentry.init({
    dsn: 'https://d50c5a162450b05076722b2031047d72@o4512671044927488.ingest.de.sentry.io/4512671105876048', environment: test ? 'development' : 'production',
    sendDefaultPii: false, maxBreadcrumbs: 0, sendClientReports: false,
    integrations: defaults => [
      ...defaults.filter(i => ['GlobalHandlers','BrowserApiErrors','InboundFilters','Dedupe'].includes(i.name)),
      Sentry.browserTracingIntegration({instrumentNavigation: false, traceFetch: false, traceXHR: false})
    ],
    tracePropagationTargets: [], tracesSampleRate: 0.1,
    beforeSend: scrub, beforeSendTransaction: scrub
  });
})();
