import assert from 'node:assert/strict';
import { test } from 'node:test';
import { countFullRecords } from './rates.mjs';
import { pairTerminals } from './pair.mjs';
import { roundLoss, summarize } from './loss.mjs';
import { assertEntry, summarizeStats } from './budget.mjs';

const record = (seed, win, plannedCutoff = false) =>
  ({ identity: [seed], payload: { seed, win }, evidence: [{}], plannedCutoff });

test('one seed per cohort and explicit cutoff', () => {
  const win = record(1, true);
  const counts = countFullRecords([win, win, record(2, false, true), record(3, null)]);
  assert.deepEqual(counts, { counts: { win: 1, loss: 0, cutoff: 1, unknown: 1, missing: 0 }, raw: 4, distinct: 3 });
  assert.throws(() => countFullRecords([win, record(1, false)]));
});

test('same seed paired only within selected cohort, excluding planned cutoffs', () => {
  assert.deepEqual(pairTerminals(
    [{ seed: 20, win: true }, { seed: 21, plannedCutoff: true, win: true }],
    [{ seed: 20, win: false }, { seed: 21, win: true }]
  ), [{ seed: 20, outcome: 'leftOnly' }]);
});

test('separate initial gap, actual round loss and downstream recovery', () => {
  assert.deepEqual(roundLoss(20, 18, 17), { betweenRounds: 2, inRound: 1, overall: 3 });
  assert.equal(roundLoss(null, 18, 17).inRound, 1);
  const result = summarize([{ loss: -1, leaks: 0, after: 18 }, { loss: null, leaks: null, after: null }], 18);
  assert.equal(result.protection, 'unverified');
  assert.equal(result.netLoss, null);
  assert.equal(result.recoveredBy, 1);
});

test('budget cutoff keeps its native stop label and checks orders', () => {
  const run = { candidates: 3, totalTicks: 4, completed: 0, considered: 1, choice: 0, stopReason: 'budget' };
  assert.equal(summarizeStats(4, 3, run).reachedLimit, true);
  assert.throws(() => summarizeStats(8, 3, run));
  assert.throws(() => assertEntry(['p', 'q'], ['q', 'p']));
});

test('absent measurements cannot certify a clean run', () => {
  for (const rows of [[], [{}], [null], [{ loss: NaN, leaks: 0 }]]) {
    const result = summarize(rows);
    assert.equal(result.protection, 'unverified');
    assert.equal(result.netLoss, null);
    assert.equal(result.startKnown, false);
  }
  assert.equal(summarize([{loss:0, leaks:0}], 9).protection, 'confirmed');
  assert.equal(summarize([{loss:1}, {}], 9).protection, 'broken');
});

test('equivalent JSON objects deduplicate despite field order', () => {
  const a = record(1, true);
  assert.equal(countFullRecords([a, {...a, payload:{win:true, seed:1}}]).distinct, 1);
  assert.throws(() => countFullRecords([record(1, true, 'false')]));
  assert.throws(() => pairTerminals([{seed:1, plannedCutoff:'false'}], []));
});
