// The questions the page asks of the leak records.
export const FINDERS = ["staff", "alarm", "outsider", "patrol", "blank"];
export const VIEWS = {
  all: { name: "All leaks", say: "leaks", keep: () => true },
  pipe: { name: "Out along the pipe", say: "gas and oil leaks out along the pipe", keep: (r) => r.at === "pipe" && r.kind !== "other" },
  big: { name: "Big gas leaks", say: "gas leaks over 10,000 cubic metres", keep: (r) => r.kind === "gas" && r.m3 >= 10000 },
  // Twelve of the 20 bursts are one paper mill's water and pulp lines, so those would drown out the rest.
  burst: { name: "Burst gas and oil pipes", say: "burst gas and oil pipes", keep: (r) => r.burst && r.kind !== "other" },
  site: { name: "At stations and plants", say: "leaks at stations and plants", keep: (r) => ["station", "plant", "storage"].includes(r.at) },
  since: { name: "Since 2020", say: "leaks since 2020", keep: (r) => r.date >= "2020" },
};
/** How many each finder noticed, and their share of the ones where the file says who. */
export function count(rows) {
  const n = Object.fromEntries(FINDERS.map((f) => [f, 0]));
  for (const r of rows) n[r.found]++;
  const known = rows.length - n.blank;
  return { n, known, share: Object.fromEntries(FINDERS.map((f) => [f, known && f !== "blank" ? (100 * n[f]) / known : 0])) };
}
/** How long each leak ran before anyone noticed, as the file tells it. */
export function delays(rows) {
  const h = rows.map((r) => r.hours).filter((x) => x !== null);
  return { known: h.length, missing: rows.length - h.length, before: h.filter((x) => x < 0).length, same: h.filter((x) => x === 0).length, hour: h.filter((x) => x > 0 && x < 1).length, day: h.filter((x) => x >= 1 && x < 24).length, longer: h.filter((x) => x >= 24).length };
}
/** Causes, counted once per leak each. A leak can have several. */
export function causes(rows) {
  const n = new Map();
  for (const r of rows) for (const c of new Set(r.cause.split(", ").filter(Boolean))) n.set(c, (n.get(c) || 0) + 1);
  return [...n].sort((a, b) => b[1] - a[1]);
}
/** Pack k dots into a box w wide, in rows, from the top. */
export const pack = (k, w, gap) => {
  const across = Math.max(1, Math.floor(w / gap));
  return Array.from({ length: k }, (_, i) => [((i % across) + 0.5) * gap, (Math.floor(i / across) + 0.5) * gap]);
};
