import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseSeriesCandidate as parse } from './french_series_candidate.mjs';
const cases = [
  ['1.5 ; 2.5', [1.5, 2.5]],
  ['1,5 ; 2,5', [1.5, 2.5]],
  ['1\u202f000,5 ; 2\u202f000,5', [1000.5, 2000.5]],
  ['1\u00a0000,5 ; 2\u00a0000,5', [1000.5, 2000.5]],
  ['1000,5 ; 2000,5', [1000.5, 2000.5]],
  ['-12\u202f345\u202f678,9 ; +1\u00a0000.5', [-12345678.9, 1000.5]],
  ['10 20\n30', [10, 20, 30]],
  ['[1,2.5,-3]', [1,2.5,-3]],
  ['1\u00a0;\u202f2', [1,2]],
  ['1e3 2,5e2', [1000,250]],
];
for (const [input, values] of cases) test(`valid input ${JSON.stringify(input)}`, () => assert.deepEqual(parse(input), {ok:true,values}));
for (const input of ['1\u202f00,5 ; 2', '1\u00a02', '1\u202f2345', 'Infinity', '[1,"2"]', '', '1,2,3']) {
  test(`invalid input ${JSON.stringify(input)}`, () => assert.equal(parse(input).ok, false));
}
