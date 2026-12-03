export const QUESTION_TYPES = [
  "clarify",
  "example",
  "challenge",
  "so_what",
  "specificity",
  "connect",
  "structure",
] as const;
export type QuestionType = (typeof QUESTION_TYPES)[number];

/** User controls on a question (plan §2.4). */
export type Control = "skip" | "refresh" | "deeper" | "new_angle" | "done";

export type Lang = "en" | "he";

export interface Question {
  id: string;
  type: QuestionType;
  text: string;
  /** "llm" = generated; "bank" = static fallback after an LLM failure. */
  source: "llm" | "bank";
  skipped?: boolean;
  rating?: 1 | -1;
  ratingReason?: "generic" | "repeated" | "off_topic";
}

export interface Turn {
  /** What the user said (transcript of the recording). */
  answer: string;
  /** The question this turn answered; undefined for the opening recording. */
  question?: Question;
}

/** Cross-session memory for a Topic (V1; optional in MVP). */
export interface TopicMemory {
  title: string;
  summary: string;
  /** Questions already asked in this topic, for de-duplication. */
  askedQuestions: string[];
  openThreads: string[];
}

export interface Gaps {
  claims: string[];
  missing_examples: string[];
  vague_terms: string[];
  contradictions: string[];
  missing_numbers: string[];
  /** 0–10: how much is left worth asking about. */
  depth_remaining: number;
}

export type EditLevel = 1 | 2 | 3;

export interface Usage {
  model: string;
  input_tokens: number;
  output_tokens: number;
  cache_read_input_tokens: number;
  cache_creation_input_tokens: number;
}
