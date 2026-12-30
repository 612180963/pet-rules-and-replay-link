import { isDeepStrictEqual } from 'node:util';

export const statuses = ['win', 'loss', 'cutoff', 'unknown', 'missing'];
export const labels = {
  win: '明确通关', loss: '明确未通关', cutoff: '计划截尾', unknown: '终局未知', missing: '结局字段缺失',
};

export function countFullRecords(records) {
  const counts = Object.fromEntries(statuses.map((status) => [status, 0]));
  const identities = new Map();
  let raw = 0;
  for (const { identity, payload, evidence, plannedCutoff = false } of records) {
    if (!Array.isArray(identity) || typeof plannedCutoff !== "boolean" || !Number.isSafeInteger(identity?.[0]) || identity.length !== 1 ||
        (payload && payload.seed !== identity[0]) || !Array.isArray(evidence) || !evidence.length) {
      throw new Error('Invalid fixed full-match record');
    }
    raw += evidence.length;
    const seed = identity[0];
    const signature = [plannedCutoff, payload ?? null];
    if (identities.has(seed)) {
      if (!isDeepStrictEqual(identities.get(seed), signature)) throw new Error('Conflicting duplicate for seed ' + seed);
      continue;
    }
    identities.set(seed, signature);
    const status = plannedCutoff ? 'cutoff' : !payload || !Object.hasOwn(payload, 'win') ? 'missing'
      : payload.win === true ? 'win' : payload.win === false ? 'loss' : 'unknown';
    counts[status]++;
  }
  return { counts, raw, distinct: identities.size };
}

export function selectGroups(groups, { batch = '', arm = '', status = '' } = {}) {
  if (status && !statuses.includes(status)) return [];
  return groups.flatMap((group) => {
    if ((batch && batch !== group.batch) || (arm && arm !== group.arm)) return [];
    const matching = status ? group.counts[status] : group.distinct;
    return matching ? [{ ...group, matching }] : [];
  });
}
