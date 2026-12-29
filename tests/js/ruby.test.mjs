import { test } from "node:test";
import assert from "node:assert/strict";
import { ruby } from "../../web/js/ruby.js";

test("neighbouring readings share one ruby, as the build renders them", () => {
  assert.equal(ruby([["上", "じょう"], ["手", "ず"], ["です"]]), "<ruby>上手<rt>じょうず</rt></ruby>です");
});

test("kana between kanji keeps their rubies apart", () => {
  assert.equal(ruby([["見", "み"], ["て"], ["聞", "き"], ["く"]]), "<ruby>見<rt>み</rt></ruby>て<ruby>聞<rt>き</rt></ruby>く");
});

test("text is escaped", () => {
  assert.equal(ruby([["<b>"]]), "&lt;b&gt;");
});
