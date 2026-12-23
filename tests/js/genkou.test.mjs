import { test } from "node:test";
import assert from "node:assert/strict";
import { layout, measure, paragraphsOf, squares } from "../../web/js/genkou.js";

const line = (row) => row.map((c) => c || "□").join("");

test("one character per square; two half-width digits share one; a space is a blank", () => {
  assert.deepEqual(squares("9時に1998年"), ["9", "時", "に", "19", "98", "年"]);
  assert.deepEqual(squares("ちょっと"), ["ち", "ょ", "っ", "と"]);
  assert.deepEqual(squares("A　B"), ["A", "", "B"]);
});

test("。or 、 before 」 shares its square", () => {
  assert.deepEqual(squares("「はい。」"), ["「", "は", "い", "。」"]);
});

test("the title starts after three blank squares and runs on", () => {
  const rows = layout({ title: "あいうえお" }, 6);
  assert.deepEqual(rows.map(line), ["□□□あいう", "えお□□□□"]);
});

test("the name sits at the right end with two blank squares after it", () => {
  const rows = layout({ name: "山田　花子" }, 10);
  assert.deepEqual(rows.map(line), ["□□□山田□花子□□"]);
});

test("each paragraph starts on a new line with one blank square", () => {
  const rows = layout({ paragraphs: ["あいう", "　えお"] }, 5);
  assert.deepEqual(rows.map(line), ["□あいう□", "□えお□□"]);
});

test("。 never starts a line: it joins the last square of the line before", () => {
  const rows = layout({ paragraphs: ["あいうえ。か"] }, 5);
  assert.deepEqual(rows.map(line), ["□あいうえ。", "か□□□□"]);
});

test("「 never ends a line", () => {
  const rows = layout({ paragraphs: ["あいう「え」"] }, 5);
  assert.deepEqual(rows.map(line), ["□あいう□", "「え」□□"]);
});

test("title, name and body together", () => {
  const rows = layout({ title: "私の町", name: "林　一", paragraphs: ["静かです。"] }, 8);
  assert.deepEqual(rows.map(line), ["□□□私の町□□", "□□□林□一□□", "□静かです。□□"]);
});

test("paragraphs are the typed lines; blank lines do not count", () => {
  assert.deepEqual(paragraphsOf("あ\n\n  \nい\r\nう"), ["あ", "い", "う"]);
});

test("measure counts characters, not blank squares, and lines", () => {
  assert.deepEqual(measure(["あいう。", "えお"], 5), { chars: 6, lines: 2 });
});
