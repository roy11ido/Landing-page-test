// Terminal prototype of the interviewer session (plan §9, step 5).
// Usage: npm run interview [-- --file opening.txt] [--free] [--level 1|2|3]
// Answers are typed (or pasted transcripts); speech-to-text plugs in later.
import { readFileSync } from "node:fs";
import { stdin as input, stdout as output } from "node:process";
import { createInterface } from "node:readline/promises";
import { Interviewer, type NextResult } from "./interviewer.js";
import { AnthropicLLM, costUSD } from "./llm.js";
import { clean, copyToLLM, toMarkdown } from "./output.js";
import type { Control, EditLevel } from "./types.js";

const args = process.argv.slice(2);
const flag = (name: string) => {
  const i = args.indexOf(name);
  return i >= 0 ? args[i + 1] : undefined;
};

const COMMANDS: Record<string, Control> = {
  "/skip": "skip",
  "/refresh": "refresh",
  "/deeper": "deeper",
  "/angle": "new_angle",
  "/done": "done",
};

async function main() {
  const rl = createInterface({ input, output });
  const llm = new AnthropicLLM();
  const iv = new Interviewer({ llm, tier: args.includes("--free") ? "free" : "pro" });

  const file = flag("--file");
  const opening = file
    ? readFileSync(file, "utf8")
    : await rl.question("What's an idea you've been chewing on?\n> ");

  let res: NextResult = await iv.start(opening);
  while (res.kind === "question") {
    const { question, suggestDone } = res;
    console.log(`\n[${question.type}${question.source === "bank" ? ", fallback" : ""}] ${question.text}`);
    console.log(
      `  /skip /refresh /deeper /angle /done  ·  /up /down to rate${suggestDone ? "  ·  (looks complete — /done?)" : ""}`,
    );
    let line = (await rl.question("> ")).trim();
    while (line === "/up" || line === "/down") {
      iv.rate(line === "/up" ? 1 : -1);
      line = (await rl.question("rated. > ")).trim();
    }
    const cmd = COMMANDS[line];
    res = cmd ? await iv.control(cmd) : await iv.answer(line);
  }
  console.log(`\nSession ended (${res.reason}).`);

  const level = Number(flag("--level") ?? 2) as EditLevel;
  const cleaned = await clean(llm, iv.turns.map((t) => t.answer).join("\n\n"), level);
  console.log(`\n=== Clean notes (level ${level}) ===\n${cleaned.text}`);
  if (cleaned.added.length) console.log(`\n⚠ Added content not in your words:\n- ${cleaned.added.join("\n- ")}`);
  console.log(`\n=== Markdown ===\n${toMarkdown(iv.turns, { title: opening.slice(0, 60) })}`);
  console.log(`=== Copy to LLM ===\n${copyToLLM(iv.turns)}`);

  const total = llm.usage.reduce((s, u) => s + costUSD(u), 0);
  const rated = iv.asked.filter((q) => q.rating);
  console.log(
    `\nQuestions: ${iv.asked.length} · skipped ${iv.asked.filter((q) => q.skipped).length} · up ${rated.filter((q) => q.rating === 1).length}/${rated.length} · LLM calls ${llm.usage.length} · cost $${total.toFixed(4)}`,
  );
  rl.close();
}

main().catch((err) => {
  console.error(err instanceof Error ? err.message : err);
  process.exit(1);
});
