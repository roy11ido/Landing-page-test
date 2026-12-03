import type { Lang, QuestionType } from "./types.js";

/** Static fallback questions, used when the LLM fails or times out (plan §4.5). */
export const BANK: Record<Lang, Record<QuestionType, string[]>> = {
  en: {
    clarify: [
      "What do you mean by that, in plain words?",
      "If a friend asked what that looks like day to day, what would you say?",
    ],
    example: [
      "When did this last happen to you?",
      "Can you walk me through one specific moment?",
    ],
    challenge: [
      "Who would disagree with this, and why might they be right?",
      "What's the strongest argument against what you just said?",
    ],
    so_what: [
      "Why should someone care about this right now?",
      "What changes for your reader if they believe you?",
    ],
    specificity: [
      "What's the number behind that?",
      "Who exactly are you thinking of?",
    ],
    connect: [
      "How does this fit with what you said before?",
      "Has your view on this changed since you last thought about it?",
    ],
    structure: [
      "If this were three points, what would they be?",
      "What's the one sentence you want people to remember?",
    ],
  },
  he: {
    clarify: ["למה בדיוק אתה מתכוון, במילים פשוטות?", "איך זה נראה ביום רגיל?"],
    example: ["מתי זה קרה לך בפעם האחרונה?", "תן לי רגע אחד ספציפי."],
    challenge: ["מי היה חולק על זה, ולמה אולי הוא צודק?", "מה הטיעון הכי חזק נגד מה שאמרת?"],
    so_what: ["למה שמישהו יתעניין בזה דווקא עכשיו?", "מה משתנה לקורא אם הוא מאמין לך?"],
    specificity: ["מה המספר מאחורי זה?", "על מי בדיוק אתה חושב?"],
    connect: ["איך זה מתחבר למה שאמרת קודם?", "השתנתה דעתך על זה מאז?"],
    structure: ["אם זה היה שלוש נקודות, מה הן?", "מה המשפט האחד שאתה רוצה שיזכרו?"],
  },
};

export function detectLang(text: string): Lang {
  const hebrew = (text.match(/[֐-׿]/g) ?? []).length;
  const latin = (text.match(/[A-Za-z]/g) ?? []).length;
  return hebrew > latin ? "he" : "en";
}
