# Tellr interviewer engine

The core of the product (plan §2.4–2.6): follow-up questions, user controls, voice-preserving cleanup, exports.
Framework-free TypeScript, so the same module can later run in a Supabase Edge Function or a Node service.

## Run

```bash
npm install
export ANTHROPIC_API_KEY=...        # or: ant auth login
npm run interview                   # type your opening idea, then answer
npm run interview -- --file idea.txt --level 1
npm run interview -- --free         # free-tier: questions on the fast model
npm test                            # 14 tests, no API calls
```

In a session: type an answer, or `/skip` `/refresh` `/deeper` `/angle` `/done`, and `/up` `/down` to rate the question.
At the end it prints clean notes (with any **added** sentences flagged), Markdown, the Copy-to-LLM prompt, and the session cost.

## How a question is chosen

1. **Extract** (Claude Haiku 5.5): claims, missing examples, vague terms, contradictions, missing numbers, `depth_remaining`.
   Cached: skip/refresh/deeper add no new speech, so they don't run it again.
2. **Generate** (Claude Sonnet 5.5 for Pro, Haiku 5.5 for Free): 3 candidates of allowed types, with the already-asked and skipped lists.
3. **Filter** (code): drop disallowed types and near-duplicates of anything asked in this session or topic.
4. Show the first; keep the rest so **Refresh** is instant.
5. Any LLM failure (timeout, refusal, bad output) → a question from the static bank (`src/bank.ts`, English + Hebrew). The user is never blocked.

Stop rules: suggest wrapping up at 5 questions, after 2 skips in a row, or when `depth_remaining ≤ 2`. Hard stop at 12.

Sonnet 5.5 calls send server-side refusal fallbacks (`fallbacks: "default"`), so a declined request is retried on another model inside the same call.
Remove it in `src/llm.ts` if you'd rather fail straight to the bank.

## Files

| File | What |
|---|---|
| `src/interviewer.ts` | Session state machine: start, answer, controls, rating, stop rules |
| `src/llm.ts` | Anthropic wrapper (structured output, caching, cost per call) and model choice |
| `src/prompts.ts` | System prompts (kept byte-stable so they cache) |
| `src/dedupe.ts` | Near-duplicate detection (word + bigram Jaccard; embeddings in V1) |
| `src/bank.ts` | Fallback questions + language detection |
| `src/output.ts` | Cleanup levels 1–3 + grounding check, Copy-to-LLM, Markdown export |
| `src/cli.ts` | Terminal prototype for the concierge test (plan §8.2 #1) |

Not here yet: speech-to-text (the vendor gets picked in the bake-off, plan §4.4), topic memory updates (V1), and the eval harness.
