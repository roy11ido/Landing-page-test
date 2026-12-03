import { describe, expect, it } from "vitest";
import type { z } from "zod";
import { isDuplicate, similarity } from "../src/dedupe.js";
import { detectLang } from "../src/bank.js";
import { Interviewer } from "../src/interviewer.js";
import type { LLM, ParseRequest } from "../src/llm.js";
import { copyToLLM, toMarkdown } from "../src/output.js";
import type { QuestionType, Usage } from "../src/types.js";

type Cand = { type: QuestionType; text: string };

/** Fake LLM: answers extraction with fixed gaps, questions from a script. */
class FakeLLM implements LLM {
  readonly usage: Usage[] = [];
  calls: { model: string; user: string }[] = [];
  constructor(
    private script: (Cand[] | Error)[],
    private depth = 8,
  ) {}
  async parse<S extends z.ZodType>(req: ParseRequest<S>): Promise<z.infer<S>> {
    this.calls.push({ model: req.model, user: req.user });
    if (req.user.includes("GAPS FOUND")) {
      const next = this.script.shift() ?? [];
      if (next instanceof Error) throw next;
      return { candidates: next.map((c) => ({ ...c, rationale: "r" })) } as z.infer<S>;
    }
    return {
      claims: ["x"],
      missing_examples: [],
      vague_terms: [],
      contradictions: [],
      missing_numbers: [],
      depth_remaining: this.depth,
    } as z.infer<S>;
  }
}

const OPENING = "I think most founders write too much and ship too little, and that's a pricing problem.";

describe("dedupe", () => {
  it("flags rephrasings and passes distinct questions", () => {
    expect(isDuplicate("When did this last happen to you?", ["When did that last happen to you?"])).toBe(true);
    expect(isDuplicate("Who would disagree with this?", ["What's the number behind that?"])).toBe(false);
    expect(similarity("", "anything")).toBe(0);
  });
});

describe("Interviewer", () => {
  it("asks the first valid candidate and caches the rest for refresh", async () => {
    const llm = new FakeLLM([
      [
        { type: "example", text: "When did a founder last over-write instead of shipping?" },
        { type: "clarify", text: "What do you mean by a pricing problem?" },
        { type: "challenge", text: "Who would say writing is shipping?" },
      ],
    ]);
    const iv = new Interviewer({ llm });
    const r1 = await iv.start(OPENING);
    expect(r1.kind === "question" && r1.question.type).toBe("example");

    const callsBefore = llm.calls.length;
    const r2 = await iv.control("refresh");
    expect(r2.kind === "question" && r2.question.text).toBe("What do you mean by a pricing problem?");
    expect(llm.calls.length).toBe(callsBefore); // zero-latency refresh, no LLM call
  });

  it("never repeats a question already asked", async () => {
    const llm = new FakeLLM([
      [{ type: "example", text: "When did this last happen to you?" }],
      [
        { type: "example", text: "When did that last happen to you?" }, // rephrasing → filtered
        { type: "specificity", text: "How many founders are we talking about?" },
      ],
    ]);
    const iv = new Interviewer({ llm });
    await iv.start(OPENING);
    const r = await iv.answer("Last month, a friend spent six weeks on a launch post.");
    expect(r.kind === "question" && r.question.text).toBe("How many founders are we talking about?");
  });

  it("skip marks the question, does not re-run extraction, and avoids the skipped direction", async () => {
    const llm = new FakeLLM([
      [{ type: "challenge", text: "Who would disagree with this?" }],
      [{ type: "so_what", text: "Why should a founder care this week?" }],
    ]);
    const iv = new Interviewer({ llm });
    await iv.start(OPENING);
    const extractCalls = () => llm.calls.filter((c) => !c.user.includes("GAPS FOUND")).length;
    const before = extractCalls();
    await iv.control("skip");
    expect(iv.asked[0]?.skipped).toBe(true);
    expect(extractCalls()).toBe(before);
    expect(llm.calls.at(-1)?.user).toContain("SKIPPED (avoid these directions):\n- Who would disagree with this?");
  });

  it("'deeper' restricts to example/specificity; 'new angle' excludes recent types", async () => {
    const llm = new FakeLLM([
      [{ type: "example", text: "When did you see this happen?" }],
      [
        { type: "challenge", text: "Who would push back hardest?" }, // not allowed for deeper
        { type: "specificity", text: "Which founder are you thinking of?" },
      ],
      [{ type: "clarify", text: "What counts as shipping for you?" }],
    ]);
    const iv = new Interviewer({ llm });
    await iv.start(OPENING);
    const deeper = await iv.control("deeper");
    expect(deeper.kind === "question" && deeper.question.type).toBe("specificity");
    expect(llm.calls.at(-1)?.user).toContain("ALLOWED TYPES: example, specificity");

    await iv.control("new_angle");
    const allowedLine = llm.calls.at(-1)?.user.split("\n").find((l) => l.startsWith("ALLOWED TYPES")) ?? "";
    expect(allowedLine).not.toContain("example");
    expect(allowedLine).not.toContain("specificity");
  });

  it("falls back to the static bank when the LLM fails — the user is never blocked", async () => {
    const llm = new FakeLLM([new Error("timeout")]);
    const iv = new Interviewer({ llm });
    const r = await iv.start(OPENING);
    expect(r.kind).toBe("question");
    expect(r.kind === "question" && r.question.source).toBe("bank");
  });

  it("falls back to Hebrew bank questions for Hebrew speech", async () => {
    const llm = new FakeLLM([new Error("refusal")]);
    const iv = new Interviewer({ llm });
    const r = await iv.start("אני חושב שרוב היזמים כותבים יותר מדי ומשיקים מעט מדי");
    expect(iv.lang).toBe("he");
    expect(r.kind === "question" && /[֐-׿]/.test(r.question.text)).toBe(true);
  });

  it("suggests wrapping up at the soft limit and stops at the hard limit", async () => {
    const script = Array.from({ length: 6 }, (_, i) => [
      { type: "example" as const, text: `Distinct question number ${["one", "two", "three", "four", "five", "six"][i]} about apples?` },
    ]);
    const iv = new Interviewer({ llm: new FakeLLM(script), softLimit: 2, hardLimit: 3 });
    const r1 = await iv.start(OPENING);
    expect(r1.kind === "question" && r1.suggestDone).toBe(false);
    const r2 = await iv.answer("answer");
    expect(r2.kind === "question" && r2.suggestDone).toBe(true);
    await iv.answer("answer");
    const r4 = await iv.answer("answer");
    expect(r4).toEqual({ kind: "done", reason: "hard_limit" });
  });

  it("suggests done when the topic is exhausted", async () => {
    const llm = new FakeLLM([[{ type: "structure", text: "What are your three points?" }]], 1);
    const iv = new Interviewer({ llm });
    const r = await iv.start(OPENING);
    expect(r.kind === "question" && r.suggestDone).toBe(true);
  });

  it("uses the fast model for free-tier questions", async () => {
    const llm = new FakeLLM([[{ type: "clarify", text: "What do you mean?" }]]);
    await new Interviewer({ llm, tier: "free" }).start(OPENING);
    expect(llm.calls.every((c) => c.model.includes("haiku"))).toBe(true);
  });

  it("only allows 'connect' with topic memory, and never re-asks memory questions", async () => {
    const llm = new FakeLLM([[{ type: "clarify", text: "What did you mean by shipping last week?" }]]);
    const iv = new Interviewer({
      llm,
      memory: { title: "Founders", summary: "Shipping beats writing.", askedQuestions: ["What did you mean by shipping last week?"], openThreads: [] },
    });
    const r = await iv.start(OPENING);
    expect(llm.calls.at(-1)?.user).toContain("connect");
    expect(r.kind === "question" && r.question.source).toBe("bank");
  });
});

describe("exports", () => {
  const turns = [
    { answer: "Opening idea." },
    { answer: "My answer.", question: { id: "1", type: "example" as const, text: "When?", source: "llm" as const } },
  ];
  it("copy-to-LLM includes the full Q&A and a no-invention instruction", () => {
    const out = copyToLLM(turns);
    expect(out).toContain("Interviewer: When?\nMe: My answer.");
    expect(out).toContain("Do not add claims");
  });
  it("markdown has Obsidian frontmatter", () => {
    const md = toMarkdown(turns, { title: 'A "quoted" idea', topic: "Founders", date: new Date("2026-12-03") });
    expect(md.startsWith('---\ntitle: "A \\"quoted\\" idea"\ndate: 2026-12-03\ntopic: "Founders"')).toBe(true);
    expect(md).toContain("## When?\n\nMy answer.");
  });
  it("detects language", () => {
    expect(detectLang("hello there")).toBe("en");
    expect(detectLang("שלום, mixed with one word")).toBe("en");
    expect(detectLang("שלום לכולם מה שלומכם")).toBe("he");
  });
});
