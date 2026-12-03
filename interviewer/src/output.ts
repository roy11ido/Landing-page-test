import { z } from "zod";
import { type LLM, MODELS } from "./llm.js";
import { CLEANUP_SYSTEM, GROUNDING_SYSTEM } from "./prompts.js";
import type { EditLevel, Turn } from "./types.js";

export interface CleanResult {
  text: string;
  /** Sentences that add content not in the transcript — shown highlighted as "added". */
  added: string[];
}

/** Voice-preserving cleanup + grounding check (plan §2.5). */
export async function clean(llm: LLM, transcript: string, level: EditLevel = 2): Promise<CleanResult> {
  const { text } = await llm.parse({
    model: level === 3 ? MODELS.smart : MODELS.fast,
    system: CLEANUP_SYSTEM,
    user: `EDIT LEVEL: ${level}\n\nTRANSCRIPT:\n${transcript}`,
    schema: z.object({ text: z.string() }),
    maxTokens: 8000,
  });
  const { added } = await llm.parse({
    model: MODELS.fast,
    system: GROUNDING_SYSTEM,
    user: `TRANSCRIPT:\n${transcript}\n\nEDITED TEXT:\n${text}`,
    schema: z.object({ added: z.array(z.string()) }),
    maxTokens: 2000,
  });
  return { text, added: added.filter((s) => text.includes(s)) };
}

/** The "Copy to ChatGPT/Claude" export: what users already do by hand (plan §2.6). */
export function copyToLLM(turns: readonly Turn[], goal = "a first draft of a post"): string {
  const body = turns
    .map((t) =>
      t.question ? `Interviewer: ${t.question.text}\nMe: ${t.answer}` : `My opening thoughts:\n${t.answer}`,
    )
    .join("\n\n");
  return [
    "Below is a voice interview where I talked through an idea. My answers are transcribed speech.",
    "",
    body,
    "",
    `Using only what I said, write ${goal}. Keep my words, phrases and tone. Do not add claims, examples or facts I did not say. Ask me if something is missing.`,
  ].join("\n");
}

/** Markdown export with frontmatter (Obsidian-compatible). */
export function toMarkdown(turns: readonly Turn[], meta: { title: string; topic?: string; date?: Date }): string {
  const date = (meta.date ?? new Date()).toISOString().slice(0, 10);
  const fm = ["---", `title: "${meta.title.replace(/"/g, '\\"')}"`, `date: ${date}`];
  if (meta.topic) fm.push(`topic: "${meta.topic.replace(/"/g, '\\"')}"`);
  fm.push("source: tellr", "---", "");
  const body = turns.map((t) => (t.question ? `## ${t.question.text}\n\n${t.answer}` : t.answer)).join("\n\n");
  return `${fm.join("\n")}${body}\n`;
}
