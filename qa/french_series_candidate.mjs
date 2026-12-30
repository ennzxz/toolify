// Candidate only: validate French grouped values before parsing numeric series.
// Integrate only into recovered Rubis source, with before/after UI tests.
const grouped = /^[+-]?\d{1,3}(?:[\u00A0\u202F]\d{3})+(?:[.,]\d+)?(?:[eE][+-]?\d+)?$/u;

export function parseSeriesCandidate(input) {
  const text = String(input).trim();
  if (!text) return { ok: false, error: 'Saisis au moins une valeur.' };
  if (text.startsWith('[')) {
    try {
      const values = JSON.parse(text);
      if (Array.isArray(values) && values.length && values.every(Number.isFinite)) {
        return { ok: true, values };
      }
    } catch { /* use the same explicit validation error */ }
    return { ok: false, error: 'Le tableau doit contenir uniquement des nombres finis.' };
  }
  // Ordinary whitespace and semicolons are delimiters. NBSP/NNBSP inside a
  // token are grouping characters, and are accepted only in valid groups.
  const tokens = text.split(/(?:;|[^\S\u00A0\u202F])+/u).map(x => x.trim()).filter(Boolean);
  const values = [];
  for (const token of tokens) {
    let normalized = token;
    if (/[\u00A0\u202F]/u.test(token)) {
      if (!grouped.test(token)) {
        return { ok: false, error: 'Sépare les nombres par « ; ». Vérifie les séparateurs de milliers.' };
      }
      normalized = token.replace(/[\u00A0\u202F]/gu, '');
    }
    const value = Number(normalized.replace(',', '.'));
    if (!Number.isFinite(value)) return { ok: false, error: 'Vérifie le format de chaque nombre.' };
    values.push(value);
  }
  return values.length ? { ok: true, values } : { ok: false, error: 'Saisis au moins une valeur.' };
}
