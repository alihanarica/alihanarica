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
  id: 'X', card: 'C-1', agent: { name: 'A', status: 'verified' },
  merchant: { name: 'M', cat: 'grocery' }, amount: 50, avg90: 50,
  credential: 'agent_token', mandate: { cap: 200, cats: ['grocery'] }, merchants10m: 1,
});

test('verified agent inside its mandate is approved with no risk points', () => {
  const d = E.decide(base());
  assert.strictEqual(d.decision, 'approve');
  assert.strictEqual(d.score, 0);
});

test('a trip booked across three merchants in one mandate session is not flagged for velocity', () => {
  const tx = Object.assign(base(), { merchant: { name: 'Air', cat: 'travel' }, mandate: { cap: 1500, cats: ['travel'], session: true }, merchants10m: 3 });
  assert.ok(!E.decide(tx).signals.some((s) => s.code === 'velocity'));
  const noSession = Object.assign(base(), { merchants10m: 3 });
  assert.ok(E.decide(noSession).signals.some((s) => s.code === 'velocity'));
});

test('an amount above the mandate cap goes to the cardholder for a step-up, not straight to decline', () => {
  const d = E.decide(Object.assign(base(), { amount: 250, avg90: 100 }));
  assert.strictEqual(d.decision, 'step_up');
  assert.strictEqual(d.reasons[0], 'The amount is above the limit the cardholder set for this agent');
});

test('an expired mandate is declined whatever the score', () => {
  const d = E.decide(Object.assign(base(), { mandate: { cap: 200, cats: ['grocery'], expired: true } }));
  assert.strictEqual(d.decision, 'decline');
  assert.strictEqual(d.reasons[0], "The cardholder's mandate has expired");
});

test('a breached card used by an unknown agent is declined', () => {
  const d = E.decide(Object.assign(base(), { agent: { name: 'U', status: 'unknown' }, breachSeen: true }));
  assert.strictEqual(d.decision, 'decline');
});

test('behaviour points are halved for a verified agent acting inside its mandate', () => {
  const inside = E.decide(Object.assign(base(), { amount: 180, avg90: 20 }));
  const registered = E.decide(Object.assign(base(), { amount: 180, avg90: 20, agent: { name: 'R', status: 'registered' } }));
  const pts = (d) => d.signals.find((s) => s.code === 'ratio_high').points;
  assert.strictEqual(pts(inside) * 2, pts(registered));
});

test('every decision carries at most three reasons, a rules version and text for every signal', () => {
  for (const tx of SAMPLE) {
    const d = E.decide(tx);
    assert.ok(d.reasons.length >= 1 && d.reasons.length <= 3, tx.id);
    assert.ok(d.rulesVersion, tx.id);
    for (const s of d.signals) assert.ok(typeof s.text === 'string' && s.text.length > 0, tx.id + ' ' + s.code);
  }
});

test('the engine is deterministic', () => {
  for (const tx of SAMPLE) assert.deepStrictEqual(E.decide(tx), E.decide(tx));
});

test('the sample morning contains all three decisions', () => {
  const seen = new Set(SAMPLE.map((tx) => E.decide(tx).decision));
  assert.deepStrictEqual([...seen].sort(), ['approve', 'decline', 'step_up']);
});
