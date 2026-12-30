export function classify(left, right) {
  if (typeof left !== 'boolean' || typeof right !== 'boolean') return 'unknown';
  if (left === right) return left ? 'bothWin' : 'neitherWin';
  return left ? 'leftOnly' : 'rightOnly';
}

// The caller selects both arms from the same registered cohort.
export function pairTerminals(left, right) {
  const index = (records) => {
    const result = new Map();
    for (const { seed, win, plannedCutoff } of records) {
      if (plannedCutoff !== undefined && typeof plannedCutoff !== 'boolean') throw new Error('Invalid cutoff flag');
      if (plannedCutoff) continue;
      if (!Number.isSafeInteger(seed) || result.has(seed)) throw new Error('Invalid or repeated seed');
      result.set(seed, win);
    }
    return result;
  };
  const a = index(left);
  const b = index(right);
  return [...a].filter(([seed]) => b.has(seed)).map(([seed, win]) => ({
    seed, outcome: classify(win, b.get(seed)),
  }));
}
