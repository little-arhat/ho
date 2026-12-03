// Rounds of drill prompts for one session. Every prompt comes once per round,
// except ones graded "easy": an easy prompt sits out the next `gap` rounds,
// and each further "easy" doubles the gap, the way Anki stretches an easy
// card's interval. "Good" and "again" bring the gap back to one round.
// A session's state is a Map from prompt key to { wait, gap }: `wait` is how
// many more rounds the prompt sits out. Nothing here touches the page.

const fresh = { wait: 0, gap: 1 };

// The prompts due in the next round, and the state after building it.
// Rounds in which nothing would be due are skipped over, so a round is empty
// only when there are no prompts at all.
export function nextRound(prompts, state) {
  const waits = prompts.map((p) => (state.get(p.key) ?? fresh).wait);
  const skip = prompts.length ? Math.min(...waits) : 0;
  const after = new Map(state);
  const due = [];
  prompts.forEach((p, i) => {
    const s = state.get(p.key) ?? fresh;
    const wait = waits[i] - skip;
    if (wait === 0) due.push(p);
    after.set(p.key, { ...s, wait: Math.max(0, wait - 1) });
  });
  return { due, resting: prompts.length - due.length, state: after };
}

// The state after grading one prompt "again", "good" or "easy".
export function graded(state, key, grade) {
  const s = state.get(key) ?? fresh;
  const after = new Map(state);
  if (grade === "easy") after.set(key, { wait: s.gap, gap: s.gap * 2 });
  else if (grade === "good" || grade === "again") after.set(key, fresh);
  else throw new Error(`unknown grade: ${grade}`);
  return after;
}
