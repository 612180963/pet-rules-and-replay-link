import assert from 'node:assert/strict';
import { test } from 'node:test';
import { compareFields, grade } from './paired_evidence.mjs';

const baseline = { queue: ['a', 'b'], state: { x: 2, y: 3 } };
const design = { design: 'single-intervention', configured: true, changed: 1 };
const witnesses = (other) => compareFields(['queue', 'state'], baseline, other, 'before');

test('object order and downstream outcome do not change the grade', () => {
  const witnessed = witnesses({ queue: ['a', 'b'], state: { y: 3, x: 2 }, outcome: 4 });
  assert.equal(grade({ ...design, witnessed, level: 'observed' }), 'single_intervention_observed');
  assert.equal(grade({ ...design, witnessed, level: 'instrumented' }), 'single_intervention_instrumented');
  assert.equal(grade({ ...design, witnessed }), 'unknown');
  assert.equal(grade({ ...design, witnessed, changed: 2 }), 'unknown');
});

test('ordered arrays and missing records are treated separately', () => {
  assert.equal(grade({ ...design, witnessed: witnesses({ queue: ['b', 'a'] }) }), 'prestate_mismatch');
  assert.equal(grade({ ...design, witnessed: witnesses({ queue: ['a', 'b'] }) }), 'unknown');
});

test('configuration comparisons retain their original scope', () => {
  assert.equal(grade({ design: 'mixed-package' }), 'mixed_configuration');
  assert.equal(grade({ design: 'registered-policy', configured: true }), 'policy_package_only');
});

test('incomplete evidence never certifies equal preconditions', () => {
  const cycle = {};
  cycle.self = cycle;
  for (const value of [null, NaN, undefined, Infinity, '', Array(1), cycle]) {
    const witnessed = compareFields(['item'], {item:[value]}, {item:[null]}, 'pre');
    assert.equal(witnessed[0].state, 'unknown');
    assert.equal(grade({...design, witnessed, level:'observed'}), 'unknown');
  }
  assert.equal(grade({...design, witnessed:Array(1), level:'observed'}), 'unknown');
  assert.equal(compareFields(['toString'], {}, {}, 'pre')[0].state, 'unknown');
});
