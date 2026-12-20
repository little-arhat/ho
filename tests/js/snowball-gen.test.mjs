import { test } from "node:test";
import assert from "node:assert/strict";
import { frameFits, generate, pick, sources } from "../../web/js/snowball-gen.js";

const part = (plain) => ({ ja: [[plain]], plain, kana: plain, say: plain, en: plain });
const piece = (lesson, plain) => ({ lesson, ...part(plain) });

const BANK = {
  pools: [
    { lesson: 4, ask: part("いつ？"), pieces: [piece(4, "毎日"), piece(5, "来週")] }, // 0
    { lesson: 5, ask: part("誰と？"), pieces: [piece(5, "友達と"), piece(7, "母と")] }, // 1
    { lesson: 6, ask: part("どこで？"), pieces: [piece(6, "家で")] }, // 2
    { lesson: 9, ask: part("どうして？"), pieces: [piece(9, "好きですから、")] }, // 3
  ],
  frames: [
    { lesson: 6, start: { ...part("魚を食べます。"), clip: "c1" }, asks: [3, 0, 1, 2] },
    { lesson: 4, start: { ...part("起きます。"), clip: "" }, asks: [0, 1] },
  ],
};
const WRITTEN = [{ lesson: 6, id: "06-x" }];

// A seeded generator, so each run sees the same "random" choices.
function seeded(seed) {
  let s = seed;
  return () => ((s = (s * 1103515245 + 12345) % 2147483648) / 2147483648);
}

test("a frame fits a lesson when two pools are usable and one part is of that lesson", () => {
  const [fish, up] = BANK.frames;
  assert.equal(frameFits(BANK, fish, 5), false); // the frame is of lesson 6
  assert.equal(frameFits(BANK, fish, 6), true);
  assert.equal(frameFits(BANK, up, 4), false); // 誰と？ only from lesson 5
  assert.equal(frameFits(BANK, up, 5), true); // 誰と？ and 来週 are of lesson 5
  assert.equal(frameFits(BANK, up, 7), true); // 母と
  assert.equal(frameFits(BANK, up, 8), false); // nothing of lesson 8
  assert.equal(frameFits(BANK, up, null), true);
});

test("a drill keeps the frame's order, uses parts of the lesson and one of it exactly", () => {
  for (let seed = 1; seed < 300; seed++) {
    const d = generate(BANK, BANK.frames[1], 7, seeded(seed));
    assert.equal(d.steps.length, 2);
    assert.deepEqual(d.steps.map((s) => s.ask.plain), ["いつ？", "誰と？"]);
    assert.equal(d.steps[1].piece.plain, "母と", "the only part of lesson 7");
    assert.equal(d.lesson, 7);
  }
  for (let seed = 1; seed < 300; seed++) {
    const d = generate(BANK, BANK.frames[0], 6, seeded(seed));
    const asks = d.steps.map((s) => s.ask.plain);
    assert.ok(!asks.includes("どうして？"), "a lesson 9 question at lesson 6");
    assert.ok(d.steps.every((s) => s.piece.lesson <= 6));
    assert.deepEqual(asks, ["いつ？", "誰と？", "どこで？"].filter((a) => asks.includes(a)));
  }
});

test("any lesson: two to four steps, and every pool turns up", () => {
  const seen = new Set(), sizes = new Set();
  for (let seed = 1; seed < 500; seed++) {
    const d = generate(BANK, BANK.frames[0], null, seeded(seed));
    sizes.add(d.steps.length);
    d.steps.forEach((s) => seen.add(s.ask.plain));
  }
  assert.deepEqual([...sizes].sort(), [2, 3, 4]);
  assert.equal(seen.size, 4);
});

test("versions join the answered pieces, in order, before the start; only the start has a clip", () => {
  const d = generate(BANK, BANK.frames[0], 6, seeded(7));
  assert.equal(d.versions.length, 1 << d.steps.length);
  assert.equal(d.versions[0].plain, "魚を食べます。");
  assert.equal(d.versions[0].clip, "c1");
  const all = d.versions[d.versions.length - 1];
  assert.equal(all.plain, d.steps.map((s) => s.piece.plain).join("") + "魚を食べます。");
  assert.equal(all.say, [...d.steps.map((s) => s.piece.say), "魚を食べます。"].join(" "));
  assert.deepEqual(all.ja, [...d.steps.map((s) => s.piece.ja[0]), ["魚を食べます。"]]);
  assert.equal(all.clip, "");
  assert.equal(d.full, null);
});

test("written drills count once each, only for their own lesson", () => {
  assert.equal(sources(BANK, WRITTEN, 6).length, 2); // the written drill and the fish frame
  assert.equal(sources(BANK, WRITTEN, 7).length, 2); // both frames, through 母と
  assert.equal(sources(BANK, WRITTEN, null).length, 3);
  assert.equal(pick(BANK, WRITTEN, 8, seeded(1)), null);
  const kinds = new Set();
  for (let seed = 1; seed < 100; seed++) kinds.add(pick(BANK, WRITTEN, 6, seeded(seed)).id ?? "made");
  assert.deepEqual([...kinds].sort(), ["06-x", "made"]);
});
