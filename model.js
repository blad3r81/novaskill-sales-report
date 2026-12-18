export const PERIODS = [
  { name: "Июнь", short: "Июн", warm: 92, hot: 9 },
  { name: "Июль", short: "Июл", warm: 127, hot: 14 },
  { name: "Август", short: "Авг", warm: 176, hot: 18 },
];
export const FUNNELS = {
  warm: { name: "Тёплые контакты", stages: [100, 64, 18, 7] },
  hot: { name: "Горячие заявки", stages: [100, 82, 61, 43] },
};
export const LOADS = {
  normal: { name: "Обычный день", contacts: 176 },
  launch: { name: "Живой запуск", contacts: 420 },
  peak: { name: "Пиковый день", contacts: 690 },
};
export const INITIAL = Object.freeze({
  period: 2,
  funnel: "warm",
  managers: 7,
  load: "normal",
  days: 5,
  reserve: 20,
});
export function calculate({
  managers = 7,
  load = "normal",
  days = 5,
  reserve = 20,
} = {}) {
  if (
    !Number.isInteger(managers) ||
    managers < 1 ||
    managers > 40 ||
    !LOADS[load] ||
    ![5, 6].includes(days) ||
    ![10, 20, 30].includes(reserve)
  )
    throw new RangeError("Некорректный сценарий");
  const hours = (48 * LOADS[load].contacts) / 176;
  const perManager = hours / managers;
  const capacity = managers * 7;
  const utilization = hours / capacity;
  const shift = Math.ceil(hours / 7);
  const continuousStaff = (hours * 7) / (7 * days);
  // Round daily coverage first: every day needs a complete, integer shift.
  const staff = Math.ceil((shift * 7) / days);
  return {
    hours,
    perManager,
    capacity,
    utilization,
    shift,
    continuousStaff,
    staff,
    withReserve: Math.ceil(staff * (1 + reserve / 100)),
    proposedStaff: Math.ceil((managers * 7) / days),
    status:
      utilization > 1 ? "deficit" : utilization < 0.85 ? "reserve" : "balance",
    gap: capacity - hours,
  };
}
export function periodMetrics(index) {
  if (!Number.isInteger(index) || !PERIODS[index])
    throw new RangeError("Некорректный период");
  const p = PERIODS[index];
  return {
    ...p,
    growth: (p.warm / PERIODS[0].warm - 1) * 100,
    ratio: p.warm / p.hot,
    evening: p.warm * 0.64,
  };
}
