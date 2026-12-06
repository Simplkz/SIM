export type Locale = "ru" | "kk";

export const LOCALE_STORAGE_KEY = "sim.locale";

export function parseLocalePreference(value: string | null): Locale {
  return value === "kk" ? "kk" : "ru";
}

export function readLocalePreference(): Locale {
  try {
    return parseLocalePreference(window.localStorage.getItem(LOCALE_STORAGE_KEY));
  } catch {
    return "ru";
  }
}

export function saveLocalePreference(locale: Locale): void {
  try {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, locale);
  } catch {
    // The preference is optional; the current page remains usable without storage.
  }
}
