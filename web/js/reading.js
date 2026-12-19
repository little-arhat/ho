// Reading texts: tap a word to see its reading, meaning and the lesson it comes from;
// switch between the story and the dialog (the choice is remembered); answer the
// comprehension questions, where a wrong answer marks the lines that hold the right one.
import { esc, ruby, translations } from "./ruby.js";
import { stored, store } from "./prefs.js";

const { words } = JSON.parse(document.getElementById("data").textContent);
const pop = document.getElementById("pop");
let open = null;

function show(b) {
  const w = words[+b.dataset.w];
  pop.innerHTML = `<div class="pop-ja keep-ruby" lang="ja">${ruby(w.ja)}</div>${translations(w)}`
    + (w.k.length ? `<div class="pop-k" lang="ja">${w.k.map((c) => `<a href="../../kanji/${c.codePointAt(0).toString(16)}/">${esc(c)}</a>`).join("")}</div>` : "")
    + `<div class="pop-src">${w.lesson === null ? "new word" : `lesson ${esc(w.lesson)}`}`
    + ` · <a href="../../words/${encodeURIComponent(w.slug)}/">word page →</a></div>`;
  pop.hidden = false;
  const r = b.getBoundingClientRect(), host = pop.offsetParent.getBoundingClientRect();
  const left = Math.max(0, Math.min(r.left - host.left, host.width - pop.offsetWidth));
  pop.style.left = `${left}px`;
  pop.style.top = `${r.bottom - host.top + 6}px`;
  open?.classList.remove("on");
  b.classList.add("on");
  open = b;
}

function hide() { pop.hidden = true; open?.classList.remove("on"); open = null; }

document.getElementById("article").addEventListener("click", (e) => {
  const b = e.target.closest(".rt-w");
  if (!b) return;
  if (b === open) hide(); else show(b);
});
document.addEventListener("click", (e) => { if (open && !e.target.closest(".rt-w, #pop")) hide(); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape") hide(); });

const FORM_KEY = "ho.rt.form";
const forms = document.getElementById("forms");

function showForm(form) {
  if (!forms.querySelector(`[data-form="${form}"]`)) form = "prose";
  forms.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.form === form)));
  document.querySelectorAll("#rt > section[data-form]").forEach((s) => { s.hidden = s.dataset.form !== form; });
  hide();
}

forms.addEventListener("click", (e) => {
  const b = e.target.closest("button[data-form]");
  if (!b) return;
  store(FORM_KEY, b.dataset.form);
  showForm(b.dataset.form);
});
showForm(stored(FORM_KEY, "prose"));

// Where the answer is: indexes of the paragraphs (story) and lines (dialog).
const sources = (q) => Object.fromEntries(["prose", "dialog"].map((form) =>
  [form, q.dataset[form].split(" ").filter(Boolean).map(Number)]));

function unmark() {
  document.querySelectorAll(".rt-hit").forEach((el) => el.classList.remove("rt-hit"));
}

// Mark the answer's lines in the form on show, or in the other form when it is not there.
function mark(q) {
  unmark();
  const src = sources(q);
  let form = forms.querySelector('[aria-pressed="true"]').dataset.form;
  if (!src[form].length) {
    form = form === "prose" ? "dialog" : "prose";
    showForm(form);
  }
  const blocks = document.querySelectorAll(`#rt > section[data-form="${form}"] > .rt-p`);
  const hits = src[form].map((i) => blocks[i]);
  hits.forEach((el) => el.classList.add("rt-hit"));
  hits[0].scrollIntoView({ behavior: "smooth", block: "center" });
}

document.querySelectorAll(".rt-q").forEach((q) => {
  const right = +q.dataset.answer;
  const verdict = q.querySelector(".rt-verdict");
  q.querySelectorAll(".rt-c").forEach((b, i) => b.addEventListener("click", () => {
    if (i === right) {
      b.classList.add("ok");
      q.querySelectorAll(".rt-c").forEach((c) => { c.disabled = true; });
      verdict.textContent = "そうです！";
      unmark();
    } else {
      b.classList.add("no");
      b.disabled = true;
      verdict.textContent = "ちがいます。";
      mark(q);
    }
  }));
});
