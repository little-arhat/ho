// The writing page: the model essay on manuscript paper, a topic for the
// chosen lesson (from ho.writing.view), and a pad that lays your draft out on
// the paper as you type. The lesson, your name and each topic's draft are
// kept in this browser.
import { stored, store } from "./prefs.js";
import { esc, ruby, translationSpans } from "./ruby.js";
import { layout, measure, paragraphsOf } from "./genkou.js";

const { model, topics } = JSON.parse(document.getElementById("data").textContent);

const HANG = /^([^。、，．」』）〕】]+)([。、，．」』）〕】]+)$/u;
const cell = (c) => {
  const m = c.match(HANG);
  return m ? `<span class="gk-c">${esc(m[1])}<span class="gk-hang">${esc(m[2])}</span></span>`
    : `<span class="gk-c">${esc(c)}</span>`;
};
function paint(el, essay) {
  el.innerHTML = layout(essay).map((row) => `<div class="gk-row">${row.map(cell).join("")}</div>`).join("");
}

paint(document.getElementById("gk-model"), model);

const LESSON = "ho.wr.lesson", NAME = "ho.wr.name";
const draftKey = (t) => `ho.wr.draft.${t.text.id}.${t.title.plain}`;
const bar = document.getElementById("wrfilter");
const card = document.getElementById("wr-topic");
const title = document.getElementById("wr-title");
const name = document.getElementById("wr-name");
const text = document.getElementById("wr-text");
const count = document.getElementById("wr-count");
const paper = document.getElementById("wr-paper");

const lessons = [...new Set(topics.map((t) => t.lesson))];
let current = stored(LESSON, "all");
if (current !== "all" && !lessons.includes(current)) current = "all";
let topic = null;

bar.innerHTML = [["all", "ALL"], ...lessons.map((n) => [n, `L${n}`])]
  .map(([v, label]) => `<button type="button" data-f="${v}">${label}</button>`).join("");

const tr = (t) => `<div class="ex-tr">${translationSpans(t)}</div>`;

function redraw() {
  const paragraphs = paragraphsOf(text.value);
  paint(paper, { title: title.value, name: name.value, paragraphs });
  const { chars, lines } = measure(paragraphs);
  count.textContent = chars ? `${chars} characters · ${lines} lines of 20 squares` : "";
}

function show(t) {
  topic = t;
  card.dataset.n = `L${t.lesson}`;
  card.innerHTML = `<h3 class="rule-title"><span lang="ja">${ruby(t.title.ja)}</span></h3>${tr(t.title)}`
    + `<div class="wr-task"><div class="ex-ja" lang="ja">${ruby(t.task.ja)}</div>${tr(t.task)}</div>`
    + `<p class="wr-ideas">Ideas: read <a href="../reading/${esc(t.text.id)}/">${translationSpans(t.text)}</a> first.`
    + (t.words.length ? " Its new words:" : "") + "</p>"
    + (t.words.length ? `<ul class="wr-words">${t.words.map((w) => `<li><a href="../words/${encodeURI(w.slug)}/" lang="ja">${ruby(w.ja)}</a>${tr(w)}</li>`).join("")}</ul>` : "");
  const draft = stored(draftKey(t), null);
  title.value = draft?.title ?? t.title.plain;
  text.value = draft?.text ?? "";
  redraw();
}

function next() {
  bar.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.f === String(current))));
  const pool = topics.filter((t) => current === "all" || t.lesson === current);
  const others = pool.filter((t) => t !== topic);
  const from = others.length ? others : pool;
  show(from[Math.floor(Math.random() * from.length)]);
}

bar.addEventListener("click", (e) => {
  const b = e.target.closest("button[data-f]");
  if (!b) return;
  current = b.dataset.f === "all" ? "all" : Number(b.dataset.f);
  store(LESSON, current);
  next();
});
document.getElementById("wr-new").addEventListener("click", next);

name.value = stored(NAME, "");
name.addEventListener("input", () => { store(NAME, name.value); redraw(); });
for (const el of [title, text]) {
  el.addEventListener("input", () => { store(draftKey(topic), { title: title.value, text: text.value }); redraw(); });
}
next();
