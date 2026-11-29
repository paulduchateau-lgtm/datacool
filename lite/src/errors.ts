/** Errors with stable codes (same codes as Studio where they exist). Fail closed: nothing is sent. */
export type PrivacyCode = "ner_unavailable" | "transmission_blocked";

export class PrivacyError extends Error {
  constructor(
    readonly code: PrivacyCode,
    readonly details: Record<string, unknown> = {},
  ) {
    super(code === "ner_unavailable" ? "La politique exige une détection neuronale, indisponible ici : rien n'a été transmis." : "Une donnée protégée serait restée visible : rien n'a été transmis.");
    this.name = "PrivacyError";
  }
}
