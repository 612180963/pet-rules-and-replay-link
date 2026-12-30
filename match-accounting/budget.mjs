import assert from 'node:assert/strict';

export function assertEntry(expected, current) {
  assert.deepEqual(current, expected, 'Branch entry differs');
}

export function assertRehearsalInput(expected, current) {
  assert.deepEqual(current, expected, 'Ordered rehearsal input differs');
}

export function summarizeStats(limit, candidates, stats) {
  assert.ok(Number.isSafeInteger(limit) && limit > 0);
  assert.ok(Number.isSafeInteger(candidates) && candidates > 0);
  assert.equal(stats.candidates, candidates, 'Native candidate count differs');
  const {totalTicks, completed, considered, stopReason, choice} = stats;
  assert.ok(Number.isSafeInteger(totalTicks) && totalTicks > 0 && totalTicks <= limit,
    'Native step count outside applied limit');
  assert.ok(Number.isSafeInteger(completed) && Number.isSafeInteger(considered) &&
    completed >= 0 && completed <= considered && considered <= candidates, 'Invalid candidate counts');
  assert.ok(Number.isSafeInteger(choice) && choice >= 0 && choice < candidates, 'Invalid chosen index');
  assert.ok(['zero','budget','exhausted'].includes(stopReason), 'Unknown native stop label');
  const reachedLimit = totalTicks === limit;
  if (stopReason === 'budget') assert.ok(reachedLimit, 'Budget stop without reaching applied limit');
  return {limit, totalTicks, completed, considered, stopReason, choice, candidates, reachedLimit};
}
