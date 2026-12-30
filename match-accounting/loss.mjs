export function difference(a, b) {
  return !Number.isFinite(a) || !Number.isFinite(b) ? null : a - b;
}

export function summarize(rows, start) {
  rows = Array.from(rows, row => row ?? {});
  const adverse = rows.some(({ loss, leaks }) => (Number.isFinite(loss) && loss > 0) || (Number.isFinite(leaks) && leaks > 0));
  const complete = rows.length > 0 && rows.every(({ loss, leaks }) => Number.isFinite(loss) && Number.isFinite(leaks) && leaks >= 0);
  const sum = (field) => rows.length > 0 && rows.every((row) => Number.isFinite(row[field]) && (field !== 'leaks' || row[field] >= 0))
    ? rows.reduce((total, row) => total + row[field], 0) : null;
  const recovery = !Number.isFinite(start) ? null : rows.findIndex(({ after }) => Number.isFinite(after) && after >= start);
  return { protection: adverse ? 'broken' : complete ? 'confirmed' : 'unverified', netLoss: sum('loss'),
    leaks: sum('leaks'), startKnown: Number.isFinite(start),
    recoveredBy: recovery === null || recovery === -1 ? null : recovery + 1 };
}

export function roundLoss(previousEnd, before, after) {
  return {
    betweenRounds: difference(previousEnd, before),
    inRound: difference(before, after),
    overall: difference(previousEnd, after),
  };
}
