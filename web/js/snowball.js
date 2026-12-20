// The snowball page: one drill at a time, written (ho.snowball) or put together
// from the bank (snowball-gen.js), for the chosen lesson. The questions come in
// random order; the learner writes the whole longer sentence for each and can
// reveal ours: the start with the pieces of the questions answered so far.
// `versions[m]` is ours after the steps in bitmask m. Only the lesson is saved.
import { stored, store } from "./prefs.js";
import { esc, ruby, translationSpans } from "./ruby.js";
import { sayButton } from "./speech.js";
import { pick, sources } from "./snowball-gen.js";

const { drills, bank, lessons } = JSON.parse(document.getElementById("data").textContent);

// Spaces and punctuation do not make two sentences different.
const norm = (s) => s.replace(/[\s　。、，,．.？?！!]/g, "");
const sameAsOurs = (text, v) => [v.plain, v.kana].some((x) => norm(x) === norm(text));

function shuffled(n) {
  const order = [...Array(n).keys()];
  for (let i = n - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
  return order;
}

const tr = (t) => `<div class="ex-tr">${translationSpans(t)}</div>`;
const sentence = (v) => `<span lang="ja">${ruby(v.ja)}</span>${sayButton(v.say, v.clip)}`;

function ours(d, mask, step) {
  return `<div class="sb-ours"><div class="sb-label">Ours</div><div class="sb-ja">${sentence(d.versions[mask])}</div>`
    + `<div class="sb-piece"><span lang="ja">＋ ${ruby(step.piece.ja)}</span>${tr(step.piece)}</div></div>`;
}

function drill(d, el) {
  let order, done; // done: [{step, text, mask}] in the order answered

  const restart = () => { order = shuffled(d.steps.length); done = []; paint(); };

  function paint() {
    const mask = done.reduce((m, x) => m | (1 << x.step), 0);
    const previous = done.length ? done[done.length - 1].text : d.versions[0].plain;
    let html = `<div class="sb-start sb-ja">${sentence(d.versions[0])}</div>${tr(d.start)}`;
    done.forEach((x, n) => {
      const s = d.steps[x.step];
      const same = sameAsOurs(x.text, d.versions[x.mask]);
      html += `<div class="sb-step"><div class="sb-ask"><span class="sb-no">${n + 1}</span><span lang="ja">${ruby(s.ask.ja)}</span> ${tr(s.ask)}</div>`
        + `<div class="sb-yours sb-ja" lang="ja">${esc(x.text)}</div>`
        + `<div class="verdict${same ? " ok" : ""}">${same ? "Same as ours." : "Compare with ours:"}</div>`
        + (same ? "" : ours(d, x.mask, s)) + "</div>";
    });
    if (done.length < d.steps.length) {
      const i = order[done.length], s = d.steps[i];
      html += `<div class="sb-step sb-now"><div class="sb-ask"><span class="sb-no">${done.length + 1}</span><span lang="ja">${ruby(s.ask.ja)}</span> ${tr(s.ask)}</div>`
        + `<textarea class="sb-input" lang="ja" rows="2" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Your longer sentence">${esc(previous)}</textarea>`
        + `<div class="row"><button type="button" class="btn sb-add" disabled>Add</button>`
        + `<button type="button" class="btn sb-peek" aria-expanded="false">Show ours</button></div>`
        + `<div class="sb-hint" hidden>${ours(d, mask | (1 << i), s)}</div></div>`;
    } else {
      const last = done[done.length - 1].text;
      // A drill put together here has no translation of the whole; its pieces have theirs.
      const meaning = d.full ? tr(d.full)
        : `<ul class="sb-parts">${d.steps.map((s) => `<li><span lang="ja">${ruby(s.piece.ja)}</span>${tr(s.piece)}</li>`).join("")}</ul>`;
      html += `<div class="sb-end"><div class="sb-label">Yours</div><div class="sb-ja" lang="ja">${esc(last)}</div>`
        + `<div class="sb-label">Ours</div><div class="sb-ja">${sentence(d.versions[mask])}</div>${meaning}`
        + `<div class="row"><button type="button" class="btn sb-again">Again, in another order</button></div></div>`;
    }
    el.innerHTML = html;

    const input = el.querySelector(".sb-input");
    if (!input) { el.querySelector(".sb-again").addEventListener("click", restart); return; }
    const add = el.querySelector(".sb-add"), peek = el.querySelector(".sb-peek"), hint = el.querySelector(".sb-hint");
    const ready = () => { add.disabled = !norm(input.value) || norm(input.value) === norm(previous); };
    const submit = () => {
      if (add.disabled) return;
      const i = order[done.length];
      done.push({ step: i, text: input.value.trim(), mask: mask | (1 << i) });
      paint();
      el.querySelector(".sb-input")?.focus();
    };
    input.addEventListener("input", ready);
    // Enter adds; but not while an input method is still composing (Enter there picks the kanji).
    input.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); submit(); } });
    add.addEventListener("click", submit);
    peek.addEventListener("click", () => {
      hint.hidden = !hint.hidden;
      peek.setAttribute("aria-expanded", String(!hint.hidden));
      peek.textContent = hint.hidden ? "Show ours" : "Hide ours";
    });
  }

  restart();
}

const KEY = "ho.sb.lesson";
const bar = document.getElementById("sbfilter");
const card = document.getElementById("sb-drill");
const none = document.getElementById("sbnone");
// "all", or a lesson that has drills; lesson chips are made for those only.
const offered = lessons.filter((n) => sources(bank, drills, n).length);
let current = stored(KEY, "all");
if (current !== "all" && !offered.includes(current)) current = "all";

bar.innerHTML = [["all", "ALL"], ...offered.map((n) => [n, `L${n}`])]
  .map(([v, label]) => `<button type="button" data-f="${v}">${label}</button>`).join("");

function next() {
  bar.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.f === String(current))));
  const d = pick(bank, drills, current === "all" ? null : current, Math.random);
  none.hidden = Boolean(d);
  card.hidden = !d;
  if (d) {
    card.dataset.n = `L${d.lesson}`;
    drill(d, card);
  }
}

bar.addEventListener("click", (e) => {
  const b = e.target.closest("button[data-f]");
  if (!b) return;
  current = b.dataset.f === "all" ? "all" : Number(b.dataset.f);
  store(KEY, current);
  next();
});
document.getElementById("sb-new").addEventListener("click", next);
next();
