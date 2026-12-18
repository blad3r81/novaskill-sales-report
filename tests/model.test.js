import test from "node:test";
import assert from "node:assert/strict";
import { calculate, periodMetrics, FUNNELS, INITIAL } from "../public/model.js";
test("August baseline separates daily coverage, weekly headcount and reserve", () => {
  const c = calculate(INITIAL);
  assert.equal(c.hours, 48);
  assert.equal(c.shift, 7);
  assert.equal(c.staff, 10);
  assert.equal(c.withReserve, 12);
  assert.equal(c.status, "balance");
  assert.equal(c.proposedStaff, 10);
});
test("6/1 keeps 8 continuous FTE distinct from 9 complete daily-shift staff", () => {
  const c = calculate({ ...INITIAL, days: 6 });
  assert.equal(c.continuousStaff, 8);
  assert.equal(c.staff, 9);
  assert.equal(c.withReserve, 11);
});
test("changing shift managers changes capacity rather than required staffing", () => {
  const a = calculate({ ...INITIAL, managers: 4 }),
    b = calculate({ ...INITIAL, managers: 10 });
  assert.equal(a.perManager, 12);
  assert.equal(a.status, "deficit");
  assert.equal(b.perManager, 4.8);
  assert.equal(b.status, "reserve");
  assert.equal(a.staff, b.staff);
});
test("launch and maximum scenarios scale explicit contact-based assumption", () => {
  const a = calculate({ ...INITIAL, load: "launch" }),
    b = calculate({ ...INITIAL, load: "peak" });
  assert.equal(a.shift, 17);
  assert.equal(a.staff, 24);
  assert.equal(a.withReserve, 29);
  assert.equal(b.shift, 27);
  assert.equal(b.staff, 38);
  assert.equal(b.withReserve, 46);
});
test("exact capacity counts as balance; reserve threshold is below 85 percent", () => {
  assert.equal(calculate({ ...INITIAL, managers: 8 }).status, "balance");
  assert.equal(calculate({ ...INITIAL, managers: 9 }).status, "reserve");
});
test("all valid scenarios round up to sufficient whole shifts and weekly staff", () => {
  for (const load of ["normal", "launch", "peak"])
    for (const days of [5, 6])
      for (const reserve of [10, 20, 30]) {
        const c = calculate({ ...INITIAL, load, days, reserve });
        assert.ok(c.shift * 7 >= c.hours);
        assert.ok(c.staff * days >= c.shift * 7);
        assert.ok(c.withReserve >= c.staff * (1 + reserve / 100));
      }
});
test("period KPI uses exact source data and explicit evening estimate", () => {
  const p = periodMetrics(2);
  assert.equal(p.warm, 176);
  assert.equal(p.hot, 18);
  assert.ok(Math.abs(p.growth - 91.304347826) < 0.00001);
  assert.equal(Math.round(p.evening), 113);
  assert.equal(periodMetrics(0).growth, 0);
});
test("funnels retain two independent source cohorts", () => {
  assert.deepEqual(FUNNELS.warm.stages, [100, 64, 18, 7]);
  assert.deepEqual(FUNNELS.hot.stages, [100, 82, 61, 43]);
});
test("invalid scenarios are rejected rather than giving misleading Infinity", () => {
  for (const patch of [
    { managers: 0 },
    { managers: 2.5 },
    { days: 7 },
    { reserve: 40 },
    { load: "unknown" },
  ])
    assert.throws(() => calculate({ ...INITIAL, ...patch }), RangeError);
  assert.throws(() => periodMetrics(3), RangeError);
});
