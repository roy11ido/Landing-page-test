import { z } from "zod";
import { BANK, detectLang } from "./bank.js";
import { isDuplicate } from "./dedupe.js";
import { type LLM, MODELS } from "./llm.js";
import { EXTRACT_SYSTEM, QUESTION_SYSTEM } from "./prompts.js";
import {
  type Control,
  type Gaps,
  type Lang,
  type Question,
  QUESTION_TYPES,
  type QuestionType,
  type TopicMemory,
  type Turn,
} from "./types.js";

const GapsSchema = z.object({
  claims: z.array(z.string()),
  missing_examples: z.array(z.string()),
  vague_terms: z.array(z.string()),
  contradictions: z.array(z.string()),
  missing_numbers: z.array(z.string()),
  depth_remaining: z.number(),
});

const CandidatesSchema = z.object({
  candidates: z.array(
    z.object({
      type: z.enum(QUESTION_TYPES),
      text: z.string(),
      rationale: z.string(),
    }),
  ),
});

export interface InterviewerOptions {
  llm: LLM;
  memory?: TopicMemory;
  /** Free tier uses the fast model for questions (plan §1.6). */
  tier?: "free" | "pro";
  /** Suggest wrapping up after this many questions. */
  softLimit?: number;
  /** Never ask more than this (cost control). */
  hardLimit?: number;
}

export type NextResult =
  | { kind: "question"; question: Question; suggestDone: boolean }
  | { kind: "done"; reason: "user" | "hard_limit" | "exhausted" };

let seq = 0;
const newId = () => `q_${Date.now().toString(36)}_${(seq++).toString(36)}`;

export class Interviewer {
  readonly turns: Turn[] = [];
  readonly asked: Question[] = [];
  lang: Lang = "en";
  private pending: Question[] = [];
  private current?: Question;
  private skipStreak = 0;
  private lastGaps?: Gaps;
  private gapsAtTurn = -1;
  private readonly opts: Required<Omit<InterviewerOptions, "memory">> & { memory?: TopicMemory };

  constructor(opts: InterviewerOptions) {
    this.opts = { tier: "pro", softLimit: 5, hardLimit: 12, ...opts };
  }

  get currentQuestion(): Question | undefined {
    return this.current;
  }

  /** Opening recording → first question. */
  async start(transcript: string): Promise<NextResult> {
    this.lang = detectLang(transcript);
    this.turns.push({ answer: transcript });
    return this.generate();
  }

  /** User answered the current question. */
  async answer(transcript: string): Promise<NextResult> {
    this.turns.push({ answer: transcript, question: this.current });
    this.skipStreak = 0;
    return this.generate();
  }

  /** Thumbs up/down on the current question (plan §2.4). */
  rate(rating: 1 | -1, reason?: Question["ratingReason"]): void {
    if (!this.current) return;
    this.current.rating = rating;
    if (reason) this.current.ratingReason = reason;
  }

  async control(c: Control): Promise<NextResult> {
    switch (c) {
      case "done":
        this.current = undefined;
        return { kind: "done", reason: "user" };
      case "skip":
        if (this.current) this.current.skipped = true;
        this.skipStreak++;
        return this.generate();
      case "refresh": {
        // Zero-latency: use a cached alternative if we have one.
        const next = this.pending.shift();
        if (next) return this.present(next);
        return this.generate();
      }
      case "deeper":
        return this.generate(["example", "specificity"]);
      case "new_angle": {
        const recent = new Set(this.asked.slice(-3).map((q) => q.type));
        const allowed = this.allowedTypes().filter((t) => !recent.has(t));
        return this.generate(allowed.length ? allowed : undefined);
      }
    }
  }

  private allowedTypes(): QuestionType[] {
    return QUESTION_TYPES.filter((t) => {
      if (t === "connect") return Boolean(this.opts.memory?.summary);
      if (t === "structure") return this.turns.length >= 3;
      return true;
    });
  }

  private previousQuestionTexts(): string[] {
    return [...this.asked.map((q) => q.text), ...(this.opts.memory?.askedQuestions ?? [])];
  }

  private async generate(forceTypes?: QuestionType[]): Promise<NextResult> {
    const answered = this.asked.filter((q) => !q.skipped).length;
    if (this.asked.length >= this.opts.hardLimit) {
      this.current = undefined;
      return { kind: "done", reason: "hard_limit" };
    }
    const allowed = forceTypes ?? this.allowedTypes();

    let candidates: Question[] = [];
    try {
      // Skip/refresh/deeper add no new speech: reuse the last extraction.
      if (this.gapsAtTurn !== this.turns.length) {
        this.lastGaps = await this.extract();
        this.gapsAtTurn = this.turns.length;
      }
      candidates = await this.ask(allowed);
    } catch {
      // Any LLM failure: never block the user — fall back to the static bank.
      candidates = [];
    }

    const previous = this.previousQuestionTexts();
    const fresh = candidates.filter(
      (q, i) =>
        allowed.includes(q.type) &&
        !isDuplicate(q.text, previous) &&
        !candidates.slice(0, i).some((p) => isDuplicate(q.text, [p.text])),
    );

    if (fresh.length === 0) {
      const fromBank = this.fromBank(allowed, previous);
      if (!fromBank) {
        this.current = undefined;
        return { kind: "done", reason: "exhausted" };
      }
      fresh.push(fromBank);
    }

    const [first, ...rest] = fresh as [Question, ...Question[]];
    this.pending = rest;
    const exhausted = (this.lastGaps?.depth_remaining ?? 10) <= 2;
    return this.present(first, answered + 1 >= this.opts.softLimit || exhausted || this.skipStreak >= 2);
  }

  private present(q: Question, suggestDone = false): NextResult {
    this.current = q;
    this.asked.push(q);
    return { kind: "question", question: q, suggestDone: suggestDone || this.skipStreak >= 2 };
  }

  private fromBank(allowed: QuestionType[], previous: string[]): Question | undefined {
    for (const type of allowed) {
      for (const text of BANK[this.lang][type]) {
        if (!isDuplicate(text, previous)) return { id: newId(), type, text, source: "bank" };
      }
    }
    return undefined;
  }

  private transcriptBlock(): string {
    return this.turns
      .map((t, i) =>
        t.question
          ? `Q${i}: ${t.question.text}\nA${i}: ${t.answer}`
          : `OPENING RECORDING:\n${t.answer}`,
      )
      .join("\n\n");
  }

  private async extract(): Promise<Gaps> {
    return this.opts.llm.parse({
      model: MODELS.fast,
      system: EXTRACT_SYSTEM,
      user: this.transcriptBlock(),
      schema: GapsSchema,
      maxTokens: 1500,
    });
  }

  private async ask(allowed: QuestionType[]): Promise<Question[]> {
    const mem = this.opts.memory;
    const user = [
      mem ? `TOPIC MEMORY (${mem.title}):\n${mem.summary}\nOpen threads: ${mem.openThreads.join("; ") || "none"}` : "",
      `CONVERSATION SO FAR:\n${this.transcriptBlock()}`,
      `GAPS FOUND:\n${JSON.stringify(this.lastGaps)}`,
      `ALREADY ASKED (never repeat):\n${this.previousQuestionTexts().map((q) => `- ${q}`).join("\n") || "- none"}`,
      `SKIPPED (avoid these directions):\n${this.asked.filter((q) => q.skipped).map((q) => `- ${q.text}`).join("\n") || "- none"}`,
      `ALLOWED TYPES: ${allowed.join(", ")}`,
      `LANGUAGE: ${this.lang === "he" ? "Hebrew" : "same as the speaker"}`,
      "Write 3 candidate questions.",
    ]
      .filter(Boolean)
      .join("\n\n");

    const out = await this.opts.llm.parse({
      model: this.opts.tier === "pro" ? MODELS.smart : MODELS.fast,
      system: QUESTION_SYSTEM,
      user,
      schema: CandidatesSchema,
      maxTokens: 1000,
      timeoutMs: 8000,
    });
    return out.candidates
      .filter((c) => c.text.trim().split(/\s+/).length <= 25)
      .map((c) => ({ id: newId(), type: c.type, text: c.text.trim(), source: "llm" as const }));
  }
}
