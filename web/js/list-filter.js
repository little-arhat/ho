// A list page's filters, search and romaji toggle; see templates/_list_tools.html.
// Each filter row (.ix-filter[data-by]) picks "all" or one value of the item
// attribute it names (data-f: the group, data-t: the kinds of word); an item
// carries its values space-separated and shows when every row matches it.
// Each item carries its search entries in data-s as folded words joined by
// spaces; searchMatches says how a query matches them. Each button shows how
// many items it would show with the other rows and the search as they are,
// and dims at zero, so a combination with nothing in it (L8 numbers) is seen
// before it is picked.
import { stored, store } from "./prefs.js";
import { searchMatches } from "./match.js";

const $ = (id) => document.getElementById(id);
const key = $("ixtools").dataset.store;
const rows = [...document.querySelectorAll(".ix-filter[data-by]")].map((bar) => {
  const by = bar.dataset.by;
  const pref = by === "f" ? `${key}.filter` : `${key}.filter.${by}`;
  const buttons = [...bar.querySelectorAll("button[data-v]")].map((b) => {
    const n = document.createElement("small");
    n.className = "ix-n";
    b.append(" ", n);
    return { b, n };
  });
  return { bar, by, pref, buttons, current: stored(pref, "all") };
});
let romaji = stored(`${key}.ro`, false);
const items = [...document.querySelectorAll(".ix-sec li[data-s]")].map((li) => ({ li, tokens: li.dataset.s.split(" ") }));

const has = (li, row, value) => value === "all" || (li.dataset[row.by] || "").split(" ").includes(value);
const matches = (li, row) => has(li, row, row.current);

function apply() {
  rows.forEach((row) => {
    if (!row.bar.querySelector(`[data-v="${row.current}"]`)) row.current = "all";
    row.bar.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.v === row.current)));
  });
  $("ixro").setAttribute("aria-pressed", String(romaji));
  document.body.classList.toggle("showro", romaji);
  const q = $("ixq").value;
  let shown = 0;
  const found = items.filter(({ tokens }) => searchMatches(tokens, q));
  items.forEach(({ li }) => { li.hidden = true; });
  found.forEach(({ li }) => {
    li.hidden = !rows.every((row) => matches(li, row));
    if (!li.hidden) shown++;
  });
  rows.forEach((row) => {
    const others = found.filter(({ li }) => rows.every((r) => r === row || matches(li, r)));
    row.buttons.forEach(({ b, n }) => {
      const count = others.filter(({ li }) => has(li, row, b.dataset.v)).length;
      n.textContent = String(count);
      b.classList.toggle("ix-none", count === 0);
    });
  });
  document.querySelectorAll(".ix-sec").forEach((s) => { s.hidden = !s.querySelector("li[data-s]:not([hidden])"); });
  $("ixnone").hidden = shown > 0;
}

rows.forEach((row) => row.bar.addEventListener("click", (e) => {
  const b = e.target.closest("button[data-v]");
  if (!b) return;
  row.current = b.dataset.v; store(row.pref, row.current); apply();
}));
$("ixro").addEventListener("click", () => { romaji = !romaji; store(`${key}.ro`, romaji); apply(); });
$("ixq").addEventListener("input", apply);
apply();
