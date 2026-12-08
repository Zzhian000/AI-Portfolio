export type ThemePreference = "light" | "dark" | "system";

export const THEME_STORAGE_KEY = "jingwen:theme";
export const THEME_CHANGE_EVENT = "jingwen:theme-changed";

const darkQuery = () =>
  typeof window !== "undefined"
    ? window.matchMedia("(prefers-color-scheme: dark)")
    : null;

export function readThemePreference(): ThemePreference {
  if (typeof window === "undefined") return "system";
  const saved = window.localStorage.getItem(THEME_STORAGE_KEY);
  return saved === "light" || saved === "dark" || saved === "system" ? saved : "system";
}

export function applyThemePreference(preference: ThemePreference) {
  if (typeof document === "undefined") return;
  const effective = preference === "system"
    ? darkQuery()?.matches
      ? "dark"
      : "light"
    : preference;
  document.documentElement.dataset.theme = effective;
  document.documentElement.dataset.themeMode = preference;
  document.documentElement.style.colorScheme = effective;
}

export function setThemePreference(preference: ThemePreference) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(THEME_STORAGE_KEY, preference);
  applyThemePreference(preference);
  window.dispatchEvent(
    new CustomEvent<ThemePreference>(THEME_CHANGE_EVENT, { detail: preference }),
  );
}

export function installThemeController() {
  if (typeof window === "undefined") return () => undefined;
  applyThemePreference(readThemePreference());

  const media = darkQuery();
  const sync = () => applyThemePreference(readThemePreference());
  const handleStorage = (event: StorageEvent) => {
    if (event.key === THEME_STORAGE_KEY) sync();
  };

  media?.addEventListener("change", sync);
  window.addEventListener("storage", handleStorage);
  window.addEventListener(THEME_CHANGE_EVENT, sync);

  return () => {
    media?.removeEventListener("change", sync);
    window.removeEventListener("storage", handleStorage);
    window.removeEventListener(THEME_CHANGE_EVENT, sync);
  };
}
