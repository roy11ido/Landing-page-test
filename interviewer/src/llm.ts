import Anthropic from "@anthropic-ai/sdk";
import { betaZodOutputFormat } from "@anthropic-ai/sdk/helpers/beta/zod";
import type { z } from "zod";
import type { Usage } from "./types.js";

/** Model per task (plan §4.5). Override with env vars. */
export const MODELS = {
  /** Interviewer questions and drafts: quality is the product. */
  smart: process.env.TELLR_MODEL_SMART ?? "claude-sonnet-5-5",
  /** Extraction, cleanup, grounding: cheap and fast. */
  fast: process.env.TELLR_MODEL_FAST ?? "claude-haiku-5-5",
} as const;

/** $ per 1M tokens (Anthropic price list, 2026-11-03). */
const PRICES: Record<string, { in: number; out: number; cacheRead: number }> = {
  "claude-sonnet-5-5": { in: 2, out: 10, cacheRead: 0.1 },
  "claude-haiku-5-5": { in: 0.1, out: 0.5, cacheRead: 0.01 },
  "claude-opus-5-5": { in: 4, out: 20, cacheRead: 0.2 },
};

export function costUSD(u: Usage): number {
  const p = PRICES[u.model];
  if (!p) return 0;
  return (
    (u.input_tokens * p.in +
      u.cache_creation_input_tokens * p.in * 1.25 +
      u.cache_read_input_tokens * p.cacheRead +
      u.output_tokens * p.out) /
    1_000_000
  );
}

export interface ParseRequest<S extends z.ZodType> {
  model: string;
  /** Stable instructions — cached. Never put per-request data here. */
  system: string;
  user: string;
  schema: S;
  maxTokens?: number;
  timeoutMs?: number;
}

/** Minimal LLM surface so the engine can be tested with a fake. */
export interface LLM {
  parse<S extends z.ZodType>(req: ParseRequest<S>): Promise<z.infer<S>>;
  readonly usage: Usage[];
}

export class LLMError extends Error {}

export class AnthropicLLM implements LLM {
  readonly usage: Usage[] = [];
  private client: Anthropic;

  constructor(client = new Anthropic()) {
    this.client = client;
  }

  async parse<S extends z.ZodType>(req: ParseRequest<S>): Promise<z.infer<S>> {
    // Sonnet 5.5 supports server-side refusal fallback; Haiku does not.
    const fallback = req.model.startsWith("claude-sonnet-5-5")
      ? { betas: ["server-side-fallback-2026-07-01"], fallbacks: "default" as const }
      : {};
    const res = await this.client.beta.messages.parse(
      {
        model: req.model,
        max_tokens: req.maxTokens ?? 2000,
        system: [{ type: "text", text: req.system, cache_control: { type: "ephemeral" } }],
        messages: [{ role: "user", content: req.user }],
        output_config: { effort: "low", format: betaZodOutputFormat(req.schema) },
        ...fallback,
      },
      { timeout: req.timeoutMs ?? 20_000, maxRetries: 1 },
    );
    this.usage.push({
      model: req.model,
      input_tokens: res.usage.input_tokens,
      output_tokens: res.usage.output_tokens,
      cache_read_input_tokens: res.usage.cache_read_input_tokens ?? 0,
      cache_creation_input_tokens: res.usage.cache_creation_input_tokens ?? 0,
    });
    if (res.stop_reason === "refusal") throw new LLMError("refusal");
    if (res.stop_reason === "max_tokens") throw new LLMError("max_tokens");
    if (res.parsed_output == null) throw new LLMError("unparseable output");
    return res.parsed_output as z.infer<S>;
  }
}
