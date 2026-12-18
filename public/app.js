import {
  PERIODS,
  FUNNELS,
  INITIAL,
  calculate,
  periodMetrics,
} from "./model.js";
const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
let state = { ...INITIAL };
const format = (n, decimals = 0) =>
  n.toLocaleString("ru-RU", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
const statuses = { deficit: "Дефицит", balance: "Баланс", reserve: "Резерв" };
function renderPeriod() {
  const p = periodMetrics(state.period);
  $('[id="warm-kpi"]').textContent = p.warm;
  $("#hot-kpi").textContent = p.hot;
  $("#growth-kpi").textContent = state.period
    ? `+${format(p.growth)}% к июню`
    : "Базовый период";
  $("#period-caption").textContent = `${p.name} 2026 · среднее за день`;
  $("#ratio-kpi").textContent =
    `1 горячая на ${format(p.ratio, 1)} тёплого контакта`;
  $("#evening-kpi").textContent = `≈${format(p.evening)}`;
  $$("[data-period]").forEach((el) =>
    el.setAttribute("aria-pressed", Number(el.dataset.period) === state.period),
  );
  const svg = $("#trend");
  const compact = svg.clientWidth < 480,
    width = compact ? 340 : 640;
  svg.setAttribute("viewBox", `0 0 ${width} 220`);
  const x = compact ? [45, 170, 305] : [65, 320, 575],
    y = (n) => 180 - n * 0.8;
  const grid = [0, 50, 100, 150, 200]
    .map(
      (n) =>
        `<line x1="${compact ? 35 : 45}" x2="${width - (compact ? 15 : 45)}" y1="${y(n)}" y2="${y(n)}" stroke="#e9edf1"/><text x="28" y="${y(n) + 4}" font-size="${compact ? 14 : 12}" fill="#607080" text-anchor="end">${n}</text>`,
    )
    .join("");
  const path = (key) =>
    PERIODS.map((p, i) => `${i ? "L" : "M"}${x[i]},${y(p[key])}`).join(" ");
  const dots = PERIODS.map(
    (p, i) =>
      `<g><line x1="${x[i]}" x2="${x[i]}" y1="20" y2="188" stroke="${i === state.period ? "#cbd5fa" : "transparent"}" stroke-dasharray="3 5"/><circle class="chart-dot" data-month="${i}" cx="${x[i]}" cy="${y(p.warm)}" r="${i === state.period ? 7 : 5}" fill="#315bfa" stroke="#fff" stroke-width="2" tabindex="0" role="button" aria-label="Выбрать ${p.name.toLowerCase()}: ${p.warm} тёплых контактов" aria-pressed="${i === state.period}"/><text x="${x[i]}" y="${y(p.warm) - 14}" font-size="${compact ? 16 : 14}" font-weight="600" fill="#315bfa" text-anchor="middle">${p.warm}</text><circle cx="${x[i]}" cy="${y(p.hot)}" r="4" fill="#819f61"/><text x="${x[i]}" y="${y(p.hot) - 11}" font-size="${compact ? 14 : 12}" fill="#526845" text-anchor="middle">${p.hot}</text><text x="${x[i]}" y="211" font-size="${compact ? 14 : 12}" fill="${i === state.period ? "#172738" : "#607080"}" font-weight="${i === state.period ? 700 : 400}" text-anchor="middle">${p.name}</text></g>`,
  ).join("");
  svg.innerHTML = `<title id="trend-title">Средний дневной поток: тёплые 92, 127, 176; горячие 9, 14, 18. Выбран ${p.name.toLowerCase()}.</title>${grid}<path d="${path("warm")}" fill="none" stroke="#315bfa" stroke-width="2.5"/><path d="${path("hot")}" fill="none" stroke="#819f61" stroke-width="2"/>${dots}`;
}
function renderFunnel() {
  const funnel = FUNNELS[state.funnel];
  const labels = [
    "Входящий поток",
    "Начали диалог",
    "Оформили заказ или внесли деньги",
    "Полностью оплатили за 14 дней",
  ];
  $("#funnel-label").textContent = funnel.name;
  $$("[data-funnel]").forEach((el) =>
    el.setAttribute("aria-pressed", el.dataset.funnel === state.funnel),
  );
  // Rows retain their identity so transitions show the change between real cohorts.
  if (!$("#funnel-bars").children.length)
    $("#funnel-bars").innerHTML = labels
      .map(
        (label, i) =>
          `<div class="funnel-row"><span>${label}</span><strong id="funnel-value-${i}"></strong><div class="funnel-rail"><div class="funnel-bar"></div></div></div>`,
      )
      .join("");
  funnel.stages.forEach((value, i) => {
    $(`#funnel-value-${i}`).textContent = value;
    $$("#funnel-bars .funnel-bar")[i].style.setProperty("--width", `${value}%`);
  });
  $("#paid-rate").innerHTML = `${funnel.stages[3]}<span>%</span>`;
}
function renderTeam() {
  const c = calculate(state);
  $("#managers").value = state.managers;
  $("#manager-count").value = state.managers;
  $("#minus").disabled = state.managers === 1;
  $("#plus").disabled = state.managers === 40;
  $("#load").value = state.load;
  $("#schedule").value = state.days;
  $("#reserve").value = state.reserve;
  $("#hours-each").textContent = format(c.perManager, 1);
  $("#capacity-status").textContent = statuses[c.status];
  $("#capacity-status").className = `status ${c.status}`;
  $("#capacity-fill").style.width = `${Math.min(100, c.utilization * 100)}%`;
  $(".capacity-track").className = `capacity-track ${c.status}`;
  $("#utilization").textContent = `${format(c.utilization * 100)}% мощности`;
  $("#capacity-gap").textContent =
    c.gap < 0
      ? `${format(-c.gap, 1)} ч не хватает`
      : `${format(c.gap, 1)} ч свободно`;
  $("#required-shift").textContent = c.shift;
  $("#staff-label").textContent =
    `Базовый штат · ${state.days}/${7 - state.days}`;
  $("#required-staff").textContent = c.staff;
  $("#reserve-label").textContent = `С резервом ${state.reserve}%`;
  $("#staff-reserve").textContent = c.withReserve;
  $("#scenario-note").textContent =
    `${format(c.hours, 1)} ч работы / день. В выбранной смене ${state.managers} чел.; её покрытие при ${state.days}/${7 - state.days} потребует ${c.proposedStaff} сотрудников.${state.load !== "normal" ? " Линейная оценка для пика, не замер." : ""}`;
}
$$("[data-period]").forEach((el) =>
  el.addEventListener("click", () => {
    state.period = Number(el.dataset.period);
    renderPeriod();
  }),
);
$("#trend").addEventListener("click", (e) => {
  const el = e.target.closest("[data-month]");
  if (el) {
    state.period = Number(el.dataset.month);
    renderPeriod();
  }
});
$("#trend").addEventListener("keydown", (e) => {
  if (["Enter", " "].includes(e.key) && e.target.matches("[data-month]")) {
    e.preventDefault();
    const month = Number(e.target.dataset.month);
    state.period = month;
    renderPeriod();
    $(`[data-month="${month}"]`).focus();
  }
});
$$("[data-funnel]").forEach((el) =>
  el.addEventListener("click", () => {
    state.funnel = el.dataset.funnel;
    renderFunnel();
  }),
);
$("#managers").addEventListener("input", (e) => {
  state.managers = Number(e.target.value);
  renderTeam();
});
$("#minus").addEventListener("click", () => {
  state.managers = Math.max(1, state.managers - 1);
  renderTeam();
});
$("#plus").addEventListener("click", () => {
  state.managers = Math.min(40, state.managers + 1);
  renderTeam();
});
$("#load").addEventListener("change", (e) => {
  state.load = e.target.value;
  renderTeam();
});
$("#schedule").addEventListener("change", (e) => {
  state.days = Number(e.target.value);
  renderTeam();
});
$("#reserve").addEventListener("change", (e) => {
  state.reserve = Number(e.target.value);
  renderTeam();
});
$("#reset").addEventListener("click", () => {
  state = { ...INITIAL };
  renderPeriod();
  renderFunnel();
  renderTeam();
});
const dialog = $("#recommendation");
let returnFocus;
function closeDialog() {
  dialog.close();
  document.body.style.overflow = "";
  returnFocus?.focus();
}
$$("[data-recommend]").forEach((el) =>
  el.addEventListener("click", () => {
    returnFocus = el;
    dialog.showModal();
    document.body.style.overflow = "hidden";
  }),
);
$("#close-dialog").addEventListener("click", closeDialog);
dialog.addEventListener("cancel", (e) => {
  e.preventDefault();
  closeDialog();
});
dialog.addEventListener("click", (e) => {
  if (e.target !== dialog) return;
  const r = dialog.getBoundingClientRect();
  if (
    e.clientX < r.left ||
    e.clientX > r.right ||
    e.clientY < r.top ||
    e.clientY > r.bottom
  )
    closeDialog();
});
$("#review-team").addEventListener("click", () => {
  closeDialog();
  $("#team").scrollIntoView({
    behavior: matchMedia("(prefers-reduced-motion: reduce)").matches
      ? "instant"
      : "smooth",
  });
});
renderPeriod();
renderFunnel();
renderTeam();

let resizeFrame;
window.addEventListener("resize", () => {
  cancelAnimationFrame(resizeFrame);
  resizeFrame = requestAnimationFrame(renderPeriod);
});
