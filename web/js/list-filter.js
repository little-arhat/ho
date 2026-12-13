// A list page's filters, search and romaji toggle; see templates/_list_tools.html.
// Each filter row (.ix-filter[data-by]) picks "all" or one value of the item
// attribute it names (data-f: the group, data-t: the kinds of word); an item
// carries its values space-separated and shows when every row matches it.
// Each item carries its search entries in data-s as folded words joined by
// spaces; searchMatches says how a query matches them.
import { stored, store } from "./prefs.js";
import { searchMatches } from "./match.js";

const $ = (id) => document.getElementById(id);
const key = $("ixtools").dataset.store;
const rows = [...document.querySelectorAll(".ix-filter[data-by]")].map((bar) => {
  const by = bar.dataset.by;
  const pref = by === "f" ? `${key}.filter` : `${key}.filter.${by}`;
  return { bar, by, pref, current: stored(pref, "all") };
});
let romaji = stored(`${key}.ro`, false);
const items = [...document.querySelectorAll(".ix-sec li[data-s]")].map((li) => ({ li, tokens: li.dataset.s.split(" ") }));

const matches = (li, row) => row.current === "all" || (li.dataset[row.by] || "").split(" ").includes(row.current);

function apply() {
  rows.forEach((row) => {
    if (!row.bar.querySelector(`[data-v="${row.current}"]`)) row.current = "all";
    row.bar.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.v === row.current)));
  });
  $("ixro").setAttribute("aria-pressed", String(romaji));
  document.body.classList.toggle("showro", romaji);
  const q = $("ixq").value;
  let shown = 0;
  items.forEach(({ li, tokens }) => {
    li.hidden = !rows.every((row) => matches(li, row)) || !searchMatches(tokens, q);
    if (!li.hidden) shown++;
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
