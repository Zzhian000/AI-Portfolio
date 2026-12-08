const META_KEY = "jingwen:draft-meta:v1";
const MAX_DRAFT_KEYS = 40;
const CLEAN_INTERVAL_MS = 10 * 60_000;

type DraftMeta = Record<string, number>;

function readMeta(): DraftMeta {
  try {
    const parsed = JSON.parse(localStorage.getItem(META_KEY) ?? "{}");
    return parsed && typeof parsed === "object" ? (parsed as DraftMeta) : {};
  } catch {
    return {};
  }
}

function draftKeys(): string[] {
  return Array.from({ length: localStorage.length }, (_, index) => localStorage.key(index))
    .filter((key): key is string => Boolean(key))
    .filter((key) => key === "career:jd-draft" || key.startsWith("career:project:"));
}

export function optimizeBrowserDraftCache() {
  const keys = draftKeys();
  const meta = readMeta();
  const now = Date.now();
  for (const key of keys) {
    if (!meta[key]) meta[key] = now;
  }
  const ordered = keys.sort((left, right) => (meta[left] ?? 0) - (meta[right] ?? 0));
  const excess = ordered.slice(0, Math.max(0, ordered.length - MAX_DRAFT_KEYS));
  for (const key of excess) {
    localStorage.removeItem(key);
    delete meta[key];
  }
  for (const key of Array.from(Object.keys(meta))) {
    if (!localStorage.getItem(key)) delete meta[key];
  }
  localStorage.setItem(META_KEY, JSON.stringify(meta));
}

export function installBrowserCacheOptimizer() {
  const run = () => optimizeBrowserDraftCache();
  if ("requestIdleCallback" in window) {
    window.requestIdleCallback(run, { timeout: 2_000 });
  } else {
    globalThis.setTimeout(run, 800);
  }
  return globalThis.setInterval(run, CLEAN_INTERVAL_MS);
}
