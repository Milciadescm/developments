import { test } from 'node:test';
import assert from 'node:assert/strict';
import { commissionSplit, loanPayment, formatMoney, COMMISSION_RULES } from '../src/index.ts';
import type { DealScenario } from '../src/index.ts';

const scenarios = Object.keys(COMMISSION_RULES) as DealScenario[];

test('every scenario splits exactly 5%', () => {
  for (const s of scenarios) {
    const r = COMMISSION_RULES[s];
    assert.equal(r.platform + r.listingAgent + r.buyerAgent, 5, s);
    for (const price of [240000, 123456.78, 999.99]) {
      const x = commissionSplit(price, s);
      assert.equal(Math.round((x.platform + x.listingAgent + x.buyerAgent) * 100), Math.round(price * 5), `${s} ${price}`);
      assert.equal(Math.round((x.buyerPays + x.ownerPays) * 100), Math.round(x.total * 100));
    }
  }
});

test('matches the database results for US$240,000', () => {
  assert.deepEqual(
    (({ platform, listingAgent, buyerAgent }) => ({ platform, listingAgent, buyerAgent }))(commissionSplit(240000, 'agent_listing')),
    { platform: 3600, listingAgent: 8400, buyerAgent: 0 });
  const d = commissionSplit(240000, 'owner_direct', { includeTransferTax: true });
  assert.equal(d.platform, 12000);
  assert.equal(d.ownerNets, 234000);
  assert.equal(d.buyerAllIn, 240000 + 6000 + 7200);
});

test('rejects bad prices', () => {
  assert.throws(() => commissionSplit(0, 'owner_direct'), /invalid_price/);
  assert.throws(() => commissionSplit(Number.NaN, 'owner_direct'), /invalid_price/);
});

test('loan payment and money format', () => {
  assert.equal(loanPayment(45000, 18, 12), 4125.6);
  assert.equal(loanPayment(1200, 0, 12), 100);
  assert.equal(formatMoney(245000), 'US$ 245,000');
  assert.equal(formatMoney(1.5), 'US$ 1.50');
  assert.equal(formatMoney(950, 'DOP'), 'RD$ 950');
});
