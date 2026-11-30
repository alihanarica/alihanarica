// Run from this folder with: node --test
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const path = require('path');

const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const grab = (id) => html.match(new RegExp('<script id="' + id + '">([\\s\\S]*?)</script>'))[1];
const load = (id) => { const m = { exports: {} }; new Function('module', grab(id))(m); return m.exports; };
const E = load('engine');
const SAMPLE = load('data');

const base = () => ({
  id: 'X', unit: 'U', tag: 'T', equipment: 'Pump', signal: 'vibration rising',
  pFail: 0.1, prodLossPerDay: 100000, downDays: 2, repairCost: 20000, energyPerDay: 0,
  safety: 'C', spare: false, windowDays: 10,
});

test('expected loss is the chance of failure times the loss if it fails, plus 30 days of extra energy', () => {
  const d = E.decide(Object.assign(base(), { energyPerDay: 1000 }));
  assert.strictEqual(d.lossIfFail, 220000);
  assert.strictEqual(Math.round(d.expected), Math.round(0.1 * 220000 + 30000));
});

test('safety-critical equipment above the threshold goes to the unit manager, whatever the money', () => {
  const d = E.decide(Object.assign(base(), { safety: 'A', pFail: 0.3, prodLossPerDay: 0, repairCost: 1000 }));
  assert.strictEqual(d.action, 'escalate');
  assert.match(d.reasons[0], /Safety-critical/);
});

test('an installed spare removes the production loss and leads to a switch-over', () => {
  const d = E.decide(Object.assign(base(), { spare: true, pFail: 0.5 }));
  assert.strictEqual(d.lossIfFail, 20000);
  assert.strictEqual(d.action, 'standby');
});

test('a large expected loss means action this week', () => {
  const d = E.decide(Object.assign(base(), { pFail: 0.3, prodLossPerDay: 500000 }));
  assert.strictEqual(d.action, 'act_week');
});

test('a medium risk waits for a window inside 30 days, but not for one beyond it', () => {
  const near = E.decide(Object.assign(base(), { pFail: 0.3, windowDays: 12 }));
  const far = E.decide(Object.assign(base(), { pFail: 0.3, windowDays: 41 }));
  assert.strictEqual(near.action, 'plan_window');
  assert.strictEqual(far.action, 'act_week');
});

test('when most of the cost is extra energy, the advice is to schedule cleaning', () => {
  const d = E.decide(Object.assign(base(), { pFail: 0.05, energyPerDay: 8000, windowDays: 41 }));
  assert.strictEqual(d.action, 'plan_window');
  assert.match(d.reasons[0], /extra energy/);
});

test('every recommendation has between one and three reasons and a rules version', () => {
  for (const a of SAMPLE) {
    const d = E.decide(a);
    assert.ok(d.reasons.length >= 1 && d.reasons.length <= 3, a.id);
    assert.ok(d.rulesVersion, a.id);
  }
});

test('the engine is deterministic', () => {
  for (const a of SAMPLE) assert.deepStrictEqual(E.decide(a), E.decide(a));
});

test('the sample morning contains all five actions', () => {
  const seen = new Set(SAMPLE.map((a) => E.decide(a).action));
  assert.deepStrictEqual([...seen].sort(), ['act_week', 'escalate', 'monitor', 'plan_window', 'standby']);
});
