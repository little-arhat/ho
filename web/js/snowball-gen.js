// Snowball drills put together from the bank (ho.snowball_bank.view): a frame,
// some of its pools and one piece from each. A drill comes out in the shape of
// a written one (ho.snowball.view): `versions[m]` is our sentence after the
// steps in bitmask m, joined from the parts, so only the start has a clip.
// Pure: randomness comes in as `rand`, a function returning [0, 1).
//
// `lesson` is a lesson number, or null for any. For lesson N a drill uses parts
// of lessons ≤ N and at least one of lesson N; written drills must be of lesson N.

const MIN_STEPS = 2, MAX_STEPS = 4;

const choice = (xs, rand) => xs[Math.floor(rand() * xs.length)];
const cap = (lesson) => lesson ?? Infinity;

function usablePools(bank, frame, lesson) {
  return frame.asks.filter((i) => {
    const p = bank.pools[i];
    return p.lesson <= cap(lesson) && p.pieces.some((x) => x.lesson <= cap(lesson));
  });
}

// The usable pools that bring something of lesson N: their question, or a piece.
function anchors(bank, frame, lesson) {
  return usablePools(bank, frame, lesson).filter((i) => {
    const p = bank.pools[i];
    return p.lesson === lesson || p.pieces.some((x) => x.lesson === lesson);
  });
}

export function frameFits(bank, frame, lesson) {
  if (frame.lesson > cap(lesson) || usablePools(bank, frame, lesson).length < MIN_STEPS) return false;
  return lesson === null || frame.lesson === lesson || anchors(bank, frame, lesson).length > 0;
}

function joined(parts, clip) {
  return {
    ja: parts.flatMap((p) => p.ja),
    plain: parts.map((p) => p.plain).join(""),
    kana: parts.map((p) => p.kana).join(""),
    say: parts.map((p) => p.say).join(" "),
    clip,
  };
}

// A drill from a frame that fits `lesson`.
export function generate(bank, frame, lesson, rand) {
  const usable = usablePools(bank, frame, lesson);
  const chosen = new Set();
  let anchor = null;
  if (lesson !== null && frame.lesson < lesson) {
    anchor = choice(anchors(bank, frame, lesson), rand);
    chosen.add(anchor);
  }
  const k = MIN_STEPS + Math.floor(rand() * (Math.min(MAX_STEPS, usable.length) - MIN_STEPS + 1));
  const rest = usable.filter((i) => !chosen.has(i));
  while (chosen.size < k) chosen.add(rest.splice(Math.floor(rand() * rest.length), 1)[0]);

  let latest = frame.lesson;
  const steps = usable.filter((i) => chosen.has(i)).map((i) => {
    const pool = bank.pools[i];
    // The anchor brings lesson N: if its question is earlier, its piece must be of lesson N.
    const fits = (x) => (i === anchor && pool.lesson < lesson ? x.lesson === lesson : x.lesson <= cap(lesson));
    const piece = choice(pool.pieces.filter(fits), rand);
    latest = Math.max(latest, pool.lesson, piece.lesson);
    return { ask: pool.ask, piece };
  });
  const versions = [];
  for (let m = 0; m < 1 << steps.length; m++) {
    versions.push(joined([...steps.filter((_, i) => m >> i & 1).map((s) => s.piece), frame.start], m ? "" : frame.start.clip));
  }
  // `lesson`: the latest lesson the drill draws on, as a written drill's is its own.
  return { lesson: latest, start: frame.start, steps, versions, full: null };
}

// Everything a new drill can come from at `lesson`: each written drill and each
// frame counts once, so written drills turn up about as often as any one frame.
export function sources(bank, drills, lesson) {
  return [
    ...drills.filter((d) => lesson === null || d.lesson === lesson).map((d) => ({ drill: d })),
    ...bank.frames.filter((f) => frameFits(bank, f, lesson)).map((f) => ({ frame: f })),
  ];
}

// A random drill for `lesson`, or null when it has none.
export function pick(bank, drills, lesson, rand) {
  const all = sources(bank, drills, lesson);
  if (!all.length) return null;
  const s = choice(all, rand);
  return s.drill ?? generate(bank, s.frame, lesson, rand);
}
