import { test } from "node:test";
import assert from "node:assert/strict";
import { graded, nextRound } from "../../web/js/rounds.js";

const P = ["a", "b", "c"].map((key) => ({ key }));
const keys = (r) => r.due.map((p) => p.key);

// Plays rounds, grading each listed prompt as given (others "good").
function play(rounds, grades) {
  let state = new Map();
  const seen = [];
  for (let i = 0; i < rounds; i++) {
    const r = nextRound(P, state);
    seen.push(keys(r));
    state = r.state;
    for (const p of r.due) state = graded(state, p.key, grades[p.key] ?? "good");
  }
  return seen;
}

test("a fresh session puts every prompt in the first round", () => {
  const r = nextRound(P, new Map());
  assert.deepEqual(keys(r), ["a", "b", "c"]);
  assert.equal(r.resting, 0);
});

test("good and again bring a prompt back next round", () => {
  assert.deepEqual(play(3, { a: "again" }), [["a", "b", "c"], ["a", "b", "c"], ["a", "b", "c"]]);
});

test("easy sits out 1, then 2, then 4 rounds", () => {
  const seen = play(12, { a: "easy" });
  const roundsWithA = seen.flatMap((ks, i) => (ks.includes("a") ? [i] : []));
  assert.deepEqual(roundsWithA, [0, 2, 5, 10]);
});

test("good after easy resets the gap to one round", () => {
  let state = graded(graded(new Map(), "a", "easy"), "a", "good");
  state = graded(state, "a", "easy");
  assert.deepEqual(state.get("a"), { wait: 1, gap: 2 });
});

test("rounds where nothing is due are skipped", () => {
  let state = new Map();
  for (const p of P) state = graded(graded(state, p.key, "easy"), p.key, "easy");
  const r = nextRound(P, state);
  assert.deepEqual(keys(r), ["a", "b", "c"]);
});

test("resting counts the prompts left out", () => {
  const state = graded(new Map(), "b", "easy");
  const r = nextRound(P, state);
  assert.deepEqual(keys(r), ["a", "c"]);
  assert.equal(r.resting, 1);
});

test("no prompts gives an empty round", () => {
  assert.deepEqual(nextRound([], new Map()).due, []);
});

test("an unknown grade is an error", () => {
  assert.throws(() => graded(new Map(), "a", "hard"), /unknown grade/);
});
