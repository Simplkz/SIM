"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

const copy = {
  ru: {
    skip: "Перейти к содержимому",
    languageLabel: "Язык интерфейса",
    languageName: "Қазақша",
    localeChanged: "Язык интерфейса изменён.",
    eyebrow: "СИСТЕМА УПРАВЛЕНИЯ ПОСТАВКАМИ",
    headline: <>Порядок в поставках<br /><em>начинается здесь.</em></>,
    description: "Единое рабочее пространство для каталога и проверки данных — с понятными шагами и контролируемым доступом.",
    login: "Войти через SSO",
    oidcPending: "OIDC-провайдер и браузерный вход пока не подключены.",
    workspace: "Перейти к рабочей области",
    workspaceNote: "Без настроенного OIDC-входа организации и рабочие данные не отображаются.",
    footnote: "CP-009 · адаптивный веб-каркас",
    visualLabel: "Схема готовности SIM",
    visualKicker: "SIM / РАБОЧЕЕ ПРОСТРАНСТВО",
    visualHeadline: <>Понятная структура.<br /><span>Доступ под контролем.</span></>,
    visualDescription: "Интерфейс готовится отдельно от провайдера входа и доменных операций.",
    interface: "Веб-интерфейс",
    interfaceDetail: "адаптивный каркас CP-009",
    inProgress: "в работе",
    oidc: "Вход OIDC",
    oidcDetail: "тестовая конфигурация не подключена",
    pending: "ожидает",
    catalog: "Каталог API",
    catalogDetail: "доступ только через сервер",
    synthetic: "Только синтетическая демонстрация",
    caption: "Без клиентских данных · без платежей · без AI",
  },
  kk: {
    skip: "Мазмұнға өту",
    languageLabel: "Интерфейс тілі",
    languageName: "Русский",
    localeChanged: "Интерфейс тілі өзгертілді.",
    eyebrow: "ЖЕТКІЗІЛІМДІ БАСҚАРУ ЖҮЙЕСІ",
    headline: <>Жеткізілімдегі тәртіп<br /><em>осы жерден басталады.</em></>,
    description: "Каталог пен деректерді тексеруге арналған ортақ жұмыс кеңістігі — түсінікті қадамдармен және бақыланатын қолжетімділікпен.",
    login: "SSO арқылы кіру",
    oidcPending: "OIDC провайдері мен браузер арқылы кіру әзірге қосылмаған.",
    workspace: "Жұмыс кеңістігін ашу",
    workspaceNote: "OIDC арқылы кіру бапталмайынша ұйымдар мен жұмыс деректері көрсетілмейді.",
    footnote: "CP-009 · бейімделетін веб-құрылым",
    visualLabel: "SIM дайындығының сызбасы",
    visualKicker: "SIM / ЖҰМЫС КЕҢІСТІГІ",
    visualHeadline: <>Түсінікті құрылым.<br /><span>Қолжетімділік бақылауда.</span></>,
    visualDescription: "Интерфейс кіру провайдері мен домендік операциялардан бөлек әзірленуде.",
    interface: "Веб-интерфейс",
    interfaceDetail: "CP-009 бейімделетін құрылымы",
    inProgress: "әзірленуде",
    oidc: "OIDC арқылы кіру",
    oidcDetail: "сынақ конфигурациясы қосылмаған",
    pending: "күтілуде",
    catalog: "Каталог API",
    catalogDetail: "тек сервер арқылы қолжетімді",
    synthetic: "Тек синтетикалық көрініс",
    caption: "Клиент деректері жоқ · төлемдер жоқ · AI жоқ",
  },
} as const;

type Locale = keyof typeof copy;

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

export default function HomePage() {
  const [locale, setLocale] = useState<Locale>("ru");
  const [announcement, setAnnouncement] = useState("");
  const t = copy[locale];

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  function changeLocale() {
    const next = locale === "ru" ? "kk" : "ru";
    setLocale(next);
    setAnnouncement(copy[next].localeChanged);
  }

  return (
    <main className="entry-page" lang={locale}>
      <a className="skip-link" href="#entry-content">{t.skip}</a>
      <section className="entry-panel" id="entry-content" aria-labelledby="entry-title">
        <div className="entry-topline">
          <div className="brand-lockup">
            <BrandMark />
            <span>SIM</span>
          </div>
          <button className="entry-locale-button" type="button" onClick={changeLocale} aria-label={t.languageLabel}>
            {t.languageName}
          </button>
        </div>
        <p className="eyebrow">{t.eyebrow}</p>
        <h1 id="entry-title">{t.headline}</h1>
        <p className="entry-description">{t.description}</p>
        <div className="entry-actions">
          <button className="button button-disabled" type="button" disabled aria-describedby="sso-status">
            {t.login}
          </button>
          <p id="sso-status" className="muted small">{t.oidcPending}</p>
          <Link className="button button-primary" href="/workspace">
            {t.workspace} <span aria-hidden="true">→</span>
          </Link>
          <p className="muted small demo-warning">{t.workspaceNote}</p>
        </div>
        <p className="entry-footnote">{t.footnote}</p>
      </section>

      <aside className="entry-visual" aria-label={t.visualLabel}>
        <div className="visual-orbit orbit-one" />
        <div className="visual-orbit orbit-two" />
        <div className="visual-glow" />
        <div className="visual-content">
          <span className="visual-kicker">{t.visualKicker}</span>
          <h2>{t.visualHeadline}</h2>
          <p>{t.visualDescription}</p>
          <div className="readiness-flow" aria-label={locale === "ru" ? "Состояние компонентов" : "Компоненттердің күйі"}>
            <div className="readiness-node ready">
              <span className="node-symbol" aria-hidden="true">✓</span>
              <span><strong>{t.interface}</strong><small>{t.interfaceDetail}</small></span>
              <span className="node-state">{t.inProgress}</span>
            </div>
            <div className="readiness-line" />
            <div className="readiness-node pending">
              <span className="node-symbol" aria-hidden="true">·</span>
              <span><strong>{t.oidc}</strong><small>{t.oidcDetail}</small></span>
              <span className="node-state">{t.pending}</span>
            </div>
            <div className="readiness-line" />
            <div className="readiness-node pending">
              <span className="node-symbol" aria-hidden="true">·</span>
              <span><strong>{t.catalog}</strong><small>{t.catalogDetail}</small></span>
              <span className="node-state">{t.pending}</span>
            </div>
          </div>
          <div className="visual-footer"><span className="pulse-dot" /> {t.synthetic}</div>
        </div>
        <div className="visual-caption">{t.caption}</div>
      </aside>
      <p className="sr-only" role="status" aria-live="polite">{announcement}</p>
    </main>
  );
}
