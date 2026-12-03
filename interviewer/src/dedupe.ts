// Lexical near-duplicate detection for questions.
// MVP: word + bigram Jaccard. V1: replace with embeddings in pgvector (plan §2.4).

const STOP = new Set(
  "a an the and or but to of in on at for with about is are was were be do does did you your yours i me my it this that what how why when who which would could should can will have has had there their they them so if as from by".split(
    " ",
  ),
);

export function normalize(text: string): string[] {
  return text
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s]/gu, " ")
    .split(/\s+/)
    .filter((w) => w.length > 1 && !STOP.has(w));
}

function features(text: string): Set<string> {
  const words = normalize(text);
  const out = new Set(words);
  for (let i = 0; i < words.length - 1; i++) out.add(`${words[i]}_${words[i + 1]}`);
  return out;
}

export function similarity(a: string, b: string): number {
  const fa = features(a);
  const fb = features(b);
  if (fa.size === 0 || fb.size === 0) return 0;
  let inter = 0;
  for (const f of fa) if (fb.has(f)) inter++;
  return inter / (fa.size + fb.size - inter);
}

/** Threshold tuned conservatively: rephrasings of the same question usually score ≥ 0.5. */
export const DUPLICATE_THRESHOLD = 0.5;

export function isDuplicate(candidate: string, previous: readonly string[]): boolean {
  return previous.some((p) => similarity(candidate, p) >= DUPLICATE_THRESHOLD);
}
