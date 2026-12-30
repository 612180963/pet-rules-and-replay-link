const MAX_DEPTH = 64;

const ownData = (o, k) => {
  const d = Object.getOwnPropertyDescriptor(o, k);
  return d && d.enumerable && "value" in d ? d.value : undefined;
};

const isPlain = (v) => {
  const p = Object.getPrototypeOf(v);
  return p === Object.prototype || p === null;
};

function canon(v, depth, path) {
  if (depth > MAX_DEPTH) return null;
  if (typeof v === "number") return Number.isFinite(v) ? `n:${v}` : null;
  if (typeof v === "string") return v.length ? `s:${JSON.stringify(v)}` : null;
  if (typeof v === "boolean") return v ? "b:true" : "b:false";
  if (v === null || typeof v !== "object" || path.has(v)) return null;

  path.add(v);
  try {
    if (Array.isArray(v)) {
      const n = v.length;
      if (Reflect.ownKeys(v).length !== n + 1) return null;
      const out = [];
      for (let i = 0; i < n; i++) {
        const item = canon(ownData(v, i), depth + 1, path);
        if (item === null) return null;
        out.push(item);
      }
      return `a[${out.join(",")}]`;
    }

    if (!isPlain(v)) return null;
    const keys = Reflect.ownKeys(v);
    if (keys.some((k) => typeof k !== "string")) return null;
    keys.sort();

    const out = [];
    for (const k of keys) {
      const item = canon(ownData(v, k), depth + 1, path);
      if (item === null) return null;
      out.push(`${JSON.stringify(k)}:${item}`);
    }
    return `o{${out.join(",")}}`;
  } catch {
    return null;
  } finally {
    path.delete(v);
  }
}

export function compareValue(a, b) {
  const ca = canon(a, 0, new Set());
  const cb = canon(b, 0, new Set());
  if (ca === null || cb === null) return "unknown";
  return ca === cb ? "equal" : "different";
}

export const compareFields = (keys, left, right, prefix) => keys.map((k) => ({ label: prefix + '.' + k, state: compareValue(ownData(left ?? {}, k), ownData(right ?? {}, k)) }));

export function grade(setting) {
  const { design, configured, witnessed, changed } = setting;
  if (design === 'mixed-package') return 'mixed_configuration';
  if (design === 'registered-policy') return configured === true ? 'policy_package_only' : 'unknown';
  if (design !== 'single-intervention' || !Array.isArray(witnessed) || !witnessed.length) return 'unknown';
  if (witnessed.some((w) => w?.state === 'different')) return 'prestate_mismatch';
  if (configured !== true || changed !== 1 || Array.from(witnessed).some((w) => w?.state !== 'equal')) return 'unknown';
  if (setting.level === 'instrumented') return 'single_intervention_instrumented';
  if (setting.level === 'observed') return 'single_intervention_observed';
  return 'unknown';
}

