import { FINDERS, VIEWS, causes, count, delays, pack } from "../leaks.js";
const $ = (id) => document.getElementById(id),
  html = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]),
  calm = matchMedia("(prefers-reduced-motion: reduce)").matches,
  num = (v) => v.toLocaleString("en-CA", { maximumFractionDigits: v < 10 ? 1 : 0 }),
  css = getComputedStyle(document.documentElement),
  COLOR = { gas: css.getPropertyValue("--gas"), liquid: css.getPropertyValue("--oil"), other: "#fff" },
  WHO = { staff: "someone working there", alarm: "an alarm in the control room", outsider: "someone from outside", patrol: "a patrol or inspection" },
  HOW = { Landowner: "a landowner", Public: "a member of the public", "3rd Party / Other Company": "another company", "Scheduled Patrol": "a scheduled patrol", "Inspection Site Visit": "an inspection visit" },
  all = count(DATA);
// Big leaks first, so each heap starts with them.
const dots = DATA.map((r) => ({ r, x: 0, y: 0, tx: 0, ty: 0, a: 1, ta: 1, wait: 0 })).sort((a, b) => (b.r.kind === "gas" ? b.r.m3 || 0 : (b.r.m3 || 0) * 100) - (a.r.kind === "gas" ? a.r.m3 || 0 : (a.r.m3 || 0) * 100));
let view = "all",
  shown = false,
  picked = null,
  gap = 11,
  moving = 0;
$("lead").textContent = `Canada’s big pipelines have reported ${DATA.length} leaks since 2015. Computers watch the pressure day and night, and sound an alarm when something looks wrong. So who spots the leaks?`;

function layout(jump) {
  const land = $("land").getBoundingClientRect(),
    pipe = $("pipe").firstElementChild;
  gap = land.width < 860 ? 9 : 11.5;
  pipe.style.height = shown && land.width < 860 ? "46px" : Math.ceil((DATA.length * gap * gap) / (land.width - 16) + gap * 1.2) + 14 + "px";
  // Make every soil box deep enough for the biggest heap it ever holds.
  document.querySelectorAll(".plot").forEach((p, i) => {
    const w = p.clientWidth - 28,
      rows = Math.ceil(all.n[FINDERS[i]] / Math.floor(w / gap));
    p.querySelector(".soil").style.minHeight = (land.width < 860 ? 46 : 50) + rows * gap + "px";
  });
  const box = $("land").getBoundingClientRect(),
    keep = VIEWS[view].keep;
  if (!shown) {
    const p = pipe.getBoundingClientRect();
    pack(dots.length, p.width - 12, gap).forEach(([x, y], i) => Object.assign(dots[i], { tx: x + 6, ty: p.top - box.top + 11 + y, ta: 1 }));
  } else
    document.querySelectorAll(".soil").forEach((s, i) => {
      const at = s.getBoundingClientRect(),
        mine = dots.filter((d) => d.r.found === FINDERS[i]),
        on = mine.filter((d) => keep(d.r));
      const w = at.width - 28,
        across = Math.floor(w / gap),
        used = Math.min(on.length, across) * gap;
      pack(on.length, w, gap).forEach(([x, y], k) => Object.assign(on[k], { tx: at.left - box.left + (at.width - used) / 2 + x, ty: at.top - box.top + 28 + y, ta: 1 }));
      mine.filter((d) => !keep(d.r)).forEach((d) => (d.ta = 0));
    });
  if (jump || calm) for (const d of dots) ((d.x = d.tx), (d.y = d.ty), (d.a = d.ta));
  dots.forEach((d) => (d.wait = calm || jump ? 0 : Math.random() * 26));
  go();
}
function paint() {
  const c = $("dots"),
    k = Math.min(2, devicePixelRatio || 1),
    w = c.clientWidth,
    h = c.clientHeight;
  if (c.width !== Math.round(w * k) || c.height !== Math.round(h * k)) ((c.width = Math.round(w * k)), (c.height = Math.round(h * k)));
  const g = c.getContext("2d");
  g.setTransform(k, 0, 0, k, 0, 0);
  g.clearRect(0, 0, w, h);
  for (const d of dots) {
    if (d.a < 0.02) continue;
    g.globalAlpha = d.a;
    g.fillStyle = COLOR[d.r.kind];
    g.beginPath();
    g.arc(d.x, d.y, gap * 0.4, 0, 7);
    g.fill();
    if (!shown) ((g.strokeStyle = "#17324a55"), (g.lineWidth = 1), g.stroke());
  }
  g.globalAlpha = 1;
  if (picked && picked.a > 0.5) {
    g.strokeStyle = shown ? "#fff" : "#17324a";
    g.lineWidth = 3;
    g.beginPath();
    g.arc(picked.x, picked.y, gap * 0.85, 0, 7);
    g.stroke();
  }
}
function go() {
  cancelAnimationFrame(moving);
  const tick = () => {
    let busy = false;
    for (const d of dots) {
      if (d.wait > 0) ((d.wait -= 1), (busy = true));
      else {
        d.x += (d.tx - d.x) * 0.12;
        d.y += (d.ty - d.y) * 0.12;
        d.a += (d.ta - d.a) * 0.16;
        busy ||= Math.abs(d.tx - d.x) + Math.abs(d.ty - d.y) > 0.3 || Math.abs(d.ta - d.a) > 0.02;
      }
    }
    paint();
    if (busy) moving = requestAnimationFrame(tick);
  };
  tick();
}
function talk() {
  const rows = DATA.filter(VIEWS[view].keep),
    c = count(rows),
    pct = Math.round(c.share.alarm),
    said = +$("guess").value;
  document.querySelectorAll(".fig").forEach((f) => (f.querySelector("b").textContent = shown ? c.n[f.dataset.f] : "?"));
  if (!shown) return;
  $("verdict").textContent = view === "all" ? `You said ${said}. It’s ${pct}. People found the rest, and ${Math.round(c.share.outsider)} in 100 were spotted by an outsider.` : rows.length < 100 ? `Out of ${rows.length} ${VIEWS[view].say}, alarms caught ${c.n.alarm} and outsiders caught ${c.n.outsider}.` : `Out of ${rows.length} ${VIEWS[view].say}, alarms caught ${pct} in 100 and outsiders caught ${Math.round(c.share.outsider)}.`;
  $("views").innerHTML = Object.entries(VIEWS).map(([k, v]) => `<button data-v="${k}" aria-pressed="${k === view}">${v.name}</button>`).join("");
}
function tell(d) {
  picked = d;
  const r = d.r,
    day = new Date(r.date + "T12:00").toLocaleDateString("en-CA", { year: "numeric", month: "long", day: "numeric" }),
    long = r.hours === null ? "The report doesn’t give both times, so nobody can say how long it ran." : r.hours < 0 ? "The report says it was noticed before it began, so one of the times is wrong." : r.hours === 0 ? "The report gives the same time for the start and the finding." : r.hours < 24 ? `It ran for ${r.hours < 1 ? `${Math.max(1, Math.round(r.hours * 60))} minutes` : `about ${Math.round(r.hours)} hour${Math.round(r.hours) === 1 ? "" : "s"}`} first.` : `By the report’s times, it ran for ${Math.round(r.hours / 24)} days first.`,
    m = r.what.match(/^(.*?) - (.*)$/),
    what = m ? `${m[2].toLowerCase()} ${m[1].toLowerCase()}` : r.what.toLowerCase();
  $("card").innerHTML = `<div><h3>Near ${html(r.near)}</h3><p>${html(r.prov)}, reported ${day}</p></div><div><p>${r.m3 === null ? "An unknown amount" : r.m3 === 0 ? "A trace" : `${num(r.m3) === "0" ? "Under 0.1" : num(r.m3)} cubic metre${r.m3 === 1 ? "" : "s"}`} of ${html(what)}${r.burst ? ", from a burst pipe" : ""}. ${r.found === "blank" ? "The report doesn’t say who noticed." : `Noticed by ${HOW[r.how] || WHO[r.found]}.`} ${long}</p><p>${html(r.by)}, ${html(r.id)}</p></div>`;
  paint();
}
$("guess").oninput = () => ($("gv").textContent = $("guess").value);
$("show").onclick = () => {
  shown = true;
  $("ask").hidden = true;
  $("after").hidden = false;
  talk();
  layout();
  tell(dots.find((d) => d.r.kind === "gas"));
};
$("views").onclick = (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  view = b.dataset.v;
  talk();
  layout();
  $("views").querySelector(`[data-v="${view}"]`).focus({ preventScroll: true });
  if (!VIEWS[view].keep(picked.r)) tell(dots.find((d) => VIEWS[view].keep(d.r)));
};
$("dots").onclick = (e) => {
  const best = dots.filter((d) => d.a > 0.5).reduce((a, d) => ((d.q = Math.hypot(d.x - e.offsetX, d.y - e.offsetY)), !a || d.q < a.q ? d : a), null);
  if (best?.q < 22) tell(best);
};

const t = delays(DATA),
  parts = [
    ["same", t.same, "#06210b", "say it was found the very moment it started"],
    ["hour", t.hour, "#ffd338", "ran for less than an hour"],
    ["day", t.day, "#ff8a1f", "ran for up to a day"],
    ["longer", t.longer, "#d0227a", "ran for more than a day"],
    ["before", t.before, "#fff", "were found before they began, which can’t be right"],
  ];
$("longtext").textContent = `Good luck finding out. Of the ${t.known} reports that give both times, ${t.same} say the leak was found at the very moment it began. That’s hard to believe, and it hides the number that matters most for judging an alarm. Another ${t.missing} leave a time out.`;
$("bar").innerHTML = parts.map(([, n, c]) => `<i style="flex:${n};background:${c}"></i>`).join("");
$("bar").setAttribute("aria-label", parts.map(([, n, , s]) => `${n} ${s}`).join(", "));
$("legend").innerHTML = parts.map(([, n, c, s]) => `<li style="--c:${c}"><b>${n}</b>${s}</li>`).join("");
const NAMES = { "Equipment Failure": "Equipment failed", "Corrosion and Cracking": "Rust and cracks", "Defect and Deterioration": "Wear, or a flaw in the part", "External Interference": "Something hit or disturbed it", "Incorrect Operation": "Someone ran it wrong", "Natural Force Damage": "Weather or ground movement", "Other Causes": "Something else" },
  why = causes(DATA).filter(([k]) => NAMES[k]);
$("causes").innerHTML = why.map(([k, n]) => `<li>${NAMES[k]}<div style="width:${(100 * n) / why[0][1]}%">${n}</div></li>`).join("");

talk();
tell(dots[0]);
document.fonts.ready.then(() => layout(true));
let wide = innerWidth;
addEventListener("resize", () => innerWidth !== wide && ((wide = innerWidth), layout(true)));
