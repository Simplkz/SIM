"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { LOCALE_STORAGE_KEY, parseLocalePreference, readLocalePreference, saveLocalePreference, type Locale } from "./locale-preference";

const copy = {
  ru: {
    skip: "Перейти к содержимому",
    localeLabel: "Язык интерфейса",
    nextLocale: "Қазақша",
    localeChanged: "Язык интерфейса переключён на русский.",
    localeUpdatedElsewhere: "Язык интерфейса изменён в другой вкладке.",
    eyebrow: "СИСТЕМА УПРАВЛЕНИЯ ПОСТАВКАМИ",
    headline: <>Порядок в поставках<br /><em>начинается здесь.</em></>,
    description: "Единое рабочее пространство для каталога, закупок и контроля данных — с понятными этапами и проверяемыми действиями.",
    login: "Войти через ZITADEL",
    loginStatus: "Вход откроется после настройки OIDC на сервере SIM. Client ID, issuer и секрет не задаются в браузере.",
    loginFailed: "Не удалось завершить вход. Проверьте серверную настройку OIDC или повторите попытку.",
    noSession: "Без подтверждённой серверной сессии SIM не показывает рабочие данные и организации.",
    footnote: "CP-009 · адаптивный веб-каркас",
    visualLabel: "Схема готовности SIM",
    kicker: "SIM / WORKSPACE",
    visualHeadline: <>Ясная структура.<br /><span>Проверяемый доступ.</span></>,
    visualDescription: "Интерфейс готовится отдельно от провайдера входа и доменных операций.",
    interface: "Интерфейс",
    interfaceState: "каркас CP-009",
    preparing: "готовится",
    oidc: "Вход OIDC",
    oidcState: "ZITADEL · ожидает настройки владельцем",
    pending: "ожидает",
    catalog: "Каталог API",
    catalogState: "read-only API подключается сервером",
    synthetic: "Только синтетическая демонстрация",
    caption: "Без клиентских данных · без платежей · без AI",
  },
  kk: {
    skip: "Негізгі мазмұнға өту",
    localeLabel: "Интерфейс тілі",
    nextLocale: "Русский",
    localeChanged: "Интерфейс тілі қазақшаға ауыстырылды.",
    localeUpdatedElsewhere: "Интерфейс тілі басқа қойындыда өзгертілді.",
    eyebrow: "ЖЕТКІЗІЛІМДЕРДІ БАСҚАРУ ЖҮЙЕСІ",
    headline: <>Жеткізілімдердегі тәртіп<br /><em>осы жерден басталады.</em></>,
    description: "Каталогқа, сатып алуға және деректерді бақылауға арналған ортақ жұмыс кеңістігі — түсінікті қадамдар мен тексерілетін әрекеттер.",
    login: "ZITADEL арқылы кіру",
    loginStatus: "Кіру SIM серверінде OIDC бапталғаннан кейін ашылады. Client ID, issuer және құпия кілт браузерде орнатылмайды.",
    loginFailed: "Кіруді аяқтау мүмкін болмады. SIM серверіндегі OIDC баптауын тексеріңіз немесе қайталап көріңіз.",
    noSession: "Сервер растаған сеанссыз SIM жұмыс деректері мен ұйымдарды көрсетпейді.",
    footnote: "CP-009 · бейімделетін веб-негізі",
    visualLabel: "SIM дайындық схемасы",
    kicker: "SIM / WORKSPACE",
    visualHeadline: <>Нақты құрылым.<br /><span>Тексерілетін қолжетімділік.</span></>,
    visualDescription: "Интерфейс кіру провайдері мен домендік операциялардан бөлек әзірленіп жатыр.",
    interface: "Интерфейс",
    interfaceState: "CP-009 негізі",
    preparing: "әзірленуде",
    oidc: "OIDC арқылы кіру",
    oidcState: "ZITADEL · иесінің баптауы күтілуде",
    pending: "күтілуде",
    catalog: "Каталог API",
    catalogState: "read-only API сервер арқылы қосылады",
    synthetic: "Тек синтетикалық демонстрация",
    caption: "Клиент деректері жоқ · төлемдер жоқ · AI жоқ",
  },
} as const;

function BrandMark() {
  return (
    <span className="brand-mark" aria-hidden="true">
      <svg viewBox="0 0 36 36" role="presentation">
        <path d="M18 2.8 31.2 10.4v15.2L18 33.2 4.8 25.6V10.4L18 2.8Z" />
        <path d="m23.8 10.2-8.3 1.1-5.2 5.2 8.3-1.1 5.2-5.2Zm-11.6 8.1 8.3-1.1 5.2 5.2-8.3 1.1-5.2-5.2Z" />
      </svg>
    </span>
  );
}

export function EntryScreen({ loginFailed }: { loginFailed: boolean }) {
  const [locale, setLocale] = useState<Locale>("ru");
  const [localeAnnouncement, setLocaleAnnouncement] = useState("");
  const t = copy[locale];

  useEffect(() => {
    setLocale(readLocalePreference());
  }, []);

  useEffect(() => {
    function syncLocale(event: StorageEvent) {
      if (event.key !== LOCALE_STORAGE_KEY && event.key !== null) return;
      const nextLocale = parseLocalePreference(event.newValue);
      setLocale(nextLocale);
      setLocaleAnnouncement(copy[nextLocale].localeUpdatedElsewhere);
    }

    window.addEventListener("storage", syncLocale);
    return () => window.removeEventListener("storage", syncLocale);
  }, []);

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  function changeLocale() {
    const nextLocale = locale === "ru" ? "kk" : "ru";
    setLocale(nextLocale);
    setLocaleAnnouncement(copy[nextLocale].localeChanged);
    saveLocalePreference(nextLocale);
  }

  return (
    <main className="entry-page">
      <a className="skip-link" href="#entry-content">{t.skip}</a>
      <section className="entry-panel" id="entry-content" aria-labelledby="entry-title">
        <div className="entry-topline">
          <div className="brand-lockup">
            <BrandMark />
            <span>SIM</span>
          </div>
          <button className="icon-button language-button entry-language-button" type="button" onClick={changeLocale} aria-label={t.localeLabel}>{t.nextLocale}</button>
          <span className="sr-only" role="status" aria-live="polite" aria-atomic="true">{localeAnnouncement}</span>
        </div>
        <p className="eyebrow">{t.eyebrow}</p>
        <h1 id="entry-title">{t.headline}</h1>
        <p className="entry-description">{t.description}</p>
        <div className="entry-actions">
          <Link className="button button-primary" href="/v1/auth/login">
            {t.login} <span aria-hidden="true">→</span>
          </Link>
          <p id="sso-status" className="muted small">{t.loginStatus}</p>
          {loginFailed && <p className="api-error" role="alert">{t.loginFailed}</p>}
          <p className="muted small demo-warning">{t.noSession}</p>
        </div>
        <p className="entry-footnote">{t.footnote}</p>
      </section>

      <aside className="entry-visual" aria-label={t.visualLabel}>
        <div className="visual-orbit orbit-one" />
        <div className="visual-orbit orbit-two" />
        <div className="visual-glow" />
        <div className="visual-content">
          <span className="visual-kicker">{t.kicker}</span>
          <h2>{t.visualHeadline}</h2>
          <p>{t.visualDescription}</p>
          <div className="readiness-flow" aria-label={t.visualLabel}>
            <div className="readiness-node ready">
              <span className="node-symbol" aria-hidden="true">✓</span>
              <span><strong>{t.interface}</strong><small>{t.interfaceState}</small></span>
              <span className="node-state">{t.preparing}</span>
            </div>
            <div className="readiness-line" />
            <div className="readiness-node pending">
              <span className="node-symbol" aria-hidden="true">·</span>
              <span><strong>{t.oidc}</strong><small>{t.oidcState}</small></span>
              <span className="node-state">{t.pending}</span>
            </div>
            <div className="readiness-line" />
            <div className="readiness-node pending">
              <span className="node-symbol" aria-hidden="true">·</span>
              <span><strong>{t.catalog}</strong><small>{t.catalogState}</small></span>
              <span className="node-state">{t.pending}</span>
            </div>
          </div>
          <div className="visual-footer"><span className="pulse-dot" />{t.synthetic}</div>
        </div>
        <div className="visual-caption">{t.caption}</div>
      </aside>
    </main>
  );
}
