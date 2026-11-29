/**
 * Reading and replacing the text of a site's input box. Rich editors (ProseMirror on Claude and
 * ChatGPT, Quill on Gemini) keep their own model of the text: writing to the DOM directly would
 * be undone or ignored. A synthetic paste goes through the editor's own handling; insertText is
 * the fallback. The result is always read back: if it differs, nothing is sent.
 */
const norm = (s: string) => s.replace(/ /g, " ").replace(/\s+/g, " ").trim();

export function readComposer(el: HTMLElement): string {
  if (el instanceof HTMLTextAreaElement || el instanceof HTMLInputElement) return el.value;
  return el.innerText;
}

export function sameText(a: string, b: string) {
  return norm(a) === norm(b);
}

const tick = () => new Promise((r) => setTimeout(r, 30));

function selectAll(el: HTMLElement) {
  el.focus();
  const range = document.createRange();
  range.selectNodeContents(el);
  const sel = window.getSelection()!;
  sel.removeAllRanges();
  sel.addRange(range);
}

export async function replaceComposer(el: HTMLElement, text: string): Promise<boolean> {
  if (el instanceof HTMLTextAreaElement || el instanceof HTMLInputElement) {
    const proto = el instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, "value")!.set!.call(el, text);
    el.dispatchEvent(new Event("input", { bubbles: true }));
    await tick();
    return sameText(el.value, text);
  }
  selectAll(el);
  const dt = new DataTransfer();
  dt.setData("text/plain", text);
  el.dispatchEvent(new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true }));
  await tick();
  if (sameText(el.innerText, text)) return true;
  selectAll(el);
  document.execCommand("insertText", false, text);
  await tick();
  return sameText(el.innerText, text);
}

export async function clearComposer(el: HTMLElement) {
  return replaceComposer(el, "");
}
