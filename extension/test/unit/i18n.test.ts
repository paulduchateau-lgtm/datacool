import { describe, expect, it } from "vitest";
import { LANGS, MESSAGES, resolveLang } from "../../src/i18n.js";

describe("interface languages", () => {
  it("every language has every key, with the same kind of value as French", () => {
    const fr = MESSAGES.fr;
    for (const l of LANGS) {
      for (const k of Object.keys(fr) as (keyof typeof fr)[]) {
        expect(typeof MESSAGES[l][k], `${l} ${k}`).toBe(typeof fr[k]);
        if (typeof fr[k] === "string") expect((MESSAGES[l][k] as string).length, `${l} ${k}`).toBeGreaterThan(0);
      }
      expect(Object.keys(MESSAGES[l]).length).toBe(Object.keys(fr).length);
    }
  });

  it("saved choice first, then browser language, then French", () => {
    expect(resolveLang("de", ["en-US"])).toBe("de");
    expect(resolveLang("auto", ["es-ES", "en"])).toBe("es");
    expect(resolveLang(undefined, ["ja-JP", "pt-BR"])).toBe("pt");
    expect(resolveLang("auto", ["ja-JP"])).toBe("fr");
    expect(resolveLang("xx", [])).toBe("fr");
  });

  it("counts and names are worded per language", () => {
    expect(MESSAGES.fr["review.replaced"](1)).toBe("1 élément remplacé");
    expect(MESSAGES.en["review.replaced"](3)).toBe("3 items replaced");
    expect(MESSAGES.de["notice.fileBlocked"]("a.pdf")).toContain("„a.pdf“");
  });
});
