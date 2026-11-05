"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

type Locale = "ru" | "kk";
type Section = "overview" | "catalog";
type OrganizationId = "demo-a" | "demo-b";

const organizations: Record<OrganizationId, { ru: string; kk: string }> = {
  "demo-a": { ru: "Синтетическая организация A", kk: "Синтетикалық ұйым A" },
  "demo-b": { ru: "Синтетическая организация B", kk: "Синтетикалық ұйым B" },
};

const dictionary = {
  ru: {
    languageName: "Қазақша",
    workspace: "Рабочее пространство",
    orgLabel: "Организация",
    overview: "Обзор",
    catalog: "Каталог",
    demo: "ДЕМО · ТОЛЬКО СИНТЕТИКА",
    noAuth: "OIDC-вход не подключён",
    noApi: "API и данные организации не подключены. Переключатель ниже — демонстрация состояния интерфейса, а не проверка членства.",
    noticeButton: "Уведомления",
    noticeText: "Сервис уведомлений не подключён.",
    endDemo: "Завершить демонстрацию",
    overviewTitle: "Рабочая среда SIMA",
    overviewIntro: "Структура интерфейса готова к подключению подтверждённых доменных контрактов.",
    overviewStatus: "Сейчас доступен только синтетический UI-каркас. Данные каталога, API и авторизованная сессия отсутствуют.",
    catalogTitle: "Каталог",
    catalogIntro: "Здесь будет рабочий список номенклатуры после согласования доменного контракта и подключения API.",
    search: "Поиск каталога",
    searchPlaceholder: "Поиск пока работает только как поле интерфейса",
    searchHelp: "Запрос хранится только в состоянии страницы и не отправляется на сервер.",
    emptyTitle: "Каталог ещё не подключён",
    emptyText: "В CP-009 нет схемы каталога или тестовых записей. Поэтому здесь не показываются вымышленные товары и действия.",
    columns: "Структура таблицы появится после утверждения полей каталога.",
    sectionLabel: "Разделы",
    accessTitle: "Граница доступа",
    accessText: "Эта демонстрация не выполняет вход, не подтверждает роль и не обращается к tenant API.",
    menuOpen: "Открыть навигацию",
    menuClose: "Закрыть навигацию",
    scrimClose: "Закрыть боковое меню",
    statusLabel: "Состояние",
    systemStatus: "Каркас интерфейса",
    notConnected: "интеграции не подключены",
    localeLabel: "Язык интерфейса",
    footer: "CP-009 · локальное состояние в памяти страницы",
    orgChanged: "Демонстрационная организация переключена. Локальное состояние очищено.",
  },
  kk: {
    languageName: "Русский",
    workspace: "Жұмыс кеңістігі",
    orgLabel: "Ұйым",
    overview: "Шолу",
    catalog: "Каталог",
    demo: "ДЕМО · ТЕК СИНТЕТИКАЛЫҚ ДЕРЕКТЕР",
    noAuth: "OIDC-кіру қосылмаған",
    noApi: "API және ұйым деректері қосылмаған. Төмендегі ауыстырғыш интерфейс күйін ғана көрсетеді, мүшелікті тексермейді.",
    noticeButton: "Хабарландырулар",
    noticeText: "Хабарландыру қызметі қосылмаған.",
    endDemo: "Демонстрацияны аяқтау",
    overviewTitle: "SIMA жұмыс ортасы",
    overviewIntro: "Интерфейс құрылымы бекітілген домендік келісімшарттарға дайын.",
    overviewStatus: "Қазір тек синтетикалық UI қаңқасы қолжетімді. Каталог деректері, API және авторизацияланған сессия жоқ.",
    catalogTitle: "Каталог",
    catalogIntro: "Домендік келісімшарт бекітіліп, API қосылғаннан кейін мұнда тауарлар тізімі болады.",
    search: "Каталогтан іздеу",
    searchPlaceholder: "Іздеу әзірге тек интерфейс өрісі ретінде жұмыс істейді",
    searchHelp: "Сұрау тек бет күйінде сақталады және серверге жіберілмейді.",
    emptyTitle: "Каталог әлі қосылмаған",
    emptyText: "CP-009 кезеңінде каталог схемасы немесе сынақ жазбалары жоқ. Сондықтан ойдан шығарылған тауарлар көрсетілмейді.",
    columns: "Кесте құрылымы каталог өрістері бекітілгеннен кейін жасалады.",
    sectionLabel: "Бөлімдер",
    accessTitle: "Қолжетімділік шекарасы",
    accessText: "Бұл демонстрация жүйеге кірмейді, рөлді растамайды және tenant API-ге қосылмайды.",
    menuOpen: "Навигацияны ашу",
    menuClose: "Навигацияны жабу",
    scrimClose: "Бүйірлік мәзірді жабу",
    statusLabel: "Күйі",
    systemStatus: "Интерфейс қаңқасы",
    notConnected: "интеграциялар қосылмаған",
    localeLabel: "Интерфейс тілі",
    footer: "CP-009 · бет жадындағы жергілікті күй",
    orgChanged: "Демонстрациялық ұйым ауыстырылды. Жергілікті күй тазартылды.",
  },
} as const;

function Icon({ name }: { name: "overview" | "catalog" | "bell" | "exit" | "menu" }) {
  const common = { width: 18, height: 18, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 1.8, strokeLinecap: "round" as const, strokeLinejoin: "round" as const, "aria-hidden": true as const };
  if (name === "overview") return <svg {...common}><rect x="3" y="3" width="7" height="7" rx="1.4" /><rect x="14" y="3" width="7" height="7" rx="1.4" /><rect x="3" y="14" width="7" height="7" rx="1.4" /><rect x="14" y="14" width="7" height="7" rx="1.4" /></svg>;
  if (name === "catalog") return <svg {...common}><path d="m12 3 8.5 4.5v9L12 21l-8.5-4.5v-9L12 3Z" /><path d="m3.8 7.8 8.2 4.5 8.2-4.5M12 12.3V21" /></svg>;
  if (name === "bell") return <svg {...common}><path d="M18 9a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4" /></svg>;
  if (name === "exit") return <svg {...common}><path d="M10 17l5-5-5-5M15 12H3M12 3h6a3 3 0 0 1 3 3v12a3 3 0 0 1-3 3h-6" /></svg>;
  return <svg {...common}><path d="M4 7h16M4 12h16M4 17h16" /></svg>;
}

export function WorkspaceShell() {
  const [locale, setLocale] = useState<Locale>("ru");
  const [organization, setOrganization] = useState<OrganizationId>("demo-a");
  const [section, setSection] = useState<Section>("overview");
  const [query, setQuery] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);
  const [noticeOpen, setNoticeOpen] = useState(false);
  const [announcement, setAnnouncement] = useState("");
  const t = dictionary[locale];

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMenuOpen(false);
        setNoticeOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  function switchOrganization(next: OrganizationId) {
    setOrganization(next);
    setQuery("");
    setAnnouncement(t.orgChanged);
    setMenuOpen(false);
  }

  function changeLocale() {
    setLocale((current) => current === "ru" ? "kk" : "ru");
    setAnnouncement("");
  }

  return (
    <div className="workspace-frame">
      <a className="skip-link" href="#main-content">Перейти к основному содержимому</a>
      <button
        className="mobile-menu-toggle"
        type="button"
        aria-label={menuOpen ? t.menuClose : t.menuOpen}
        aria-expanded={menuOpen}
        aria-controls="primary-navigation"
        onClick={() => setMenuOpen((open) => !open)}
      >
        <Icon name="menu" />
      </button>
      {menuOpen && <button className="nav-scrim" aria-label={t.scrimClose} onClick={() => setMenuOpen(false)} />}
      <aside className={`sidebar ${menuOpen ? "sidebar-open" : ""}`} id="primary-navigation">
        <Link href="/workspace" className="brand-lockup sidebar-brand" aria-label="SIMA">
          <span className="brand-mark" aria-hidden="true"><svg viewBox="0 0 36 36"><path d="M18 2.8 31.2 10.4v15.2L18 33.2 4.8 25.6V10.4L18 2.8Z" /><path d="m23.8 10.2-8.3 1.1-5.2 5.2 8.3-1.1 5.2-5.2Zm-11.6 8.1 8.3-1.1 5.2 5.2-8.3 1.1-5.2-5.2Z" /></svg></span>
          <span>SIMA</span>
        </Link>
        <div className="sidebar-caption">{t.sectionLabel}</div>
        <nav className="primary-nav" aria-label={t.sectionLabel}>
          <button className={section === "overview" ? "nav-item active" : "nav-item"} aria-current={section === "overview" ? "page" : undefined} onClick={() => { setSection("overview"); setMenuOpen(false); }}>
            <Icon name="overview" /><span>{t.overview}</span>
          </button>
          <button className={section === "catalog" ? "nav-item active" : "nav-item"} aria-current={section === "catalog" ? "page" : undefined} onClick={() => { setSection("catalog"); setMenuOpen(false); }}>
            <Icon name="catalog" /><span>{t.catalog}</span>
          </button>
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-status"><span className="status-dot" /><span>{t.notConnected}</span></div>
          <Link href="/" className="logout-link"><Icon name="exit" /><span>{t.endDemo}</span></Link>
          <p className="sidebar-version">SIMA · CP-009</p>
        </div>
      </aside>

      <div className="workspace-main">
        <header className="topbar">
          <div className="topbar-heading">
            <span className="topbar-kicker">{t.workspace}</span>
            <strong>{locale === "ru" ? organizations[organization].ru : organizations[organization].kk}</strong>
          </div>
          <div className="topbar-actions">
            <label className="organization-picker">
              <span className="sr-only">{t.orgLabel}</span>
              <select aria-label={t.orgLabel} value={organization} onChange={(event) => switchOrganization(event.target.value as OrganizationId)}>
                <option value="demo-a">{locale === "ru" ? organizations["demo-a"].ru : organizations["demo-a"].kk}</option>
                <option value="demo-b">{locale === "ru" ? organizations["demo-b"].ru : organizations["demo-b"].kk}</option>
              </select>
            </label>
            <button className="icon-button language-button" type="button" onClick={changeLocale} aria-label={t.localeLabel}>{t.languageName}</button>
            <div className="notice-wrap">
              <button className="icon-button notice-button" type="button" aria-label={t.noticeButton} aria-expanded={noticeOpen} aria-controls="notice-panel" onClick={() => setNoticeOpen((open) => !open)}>
                <Icon name="bell" />
              </button>
              {noticeOpen && <div className="notice-panel" id="notice-panel" role="status">{t.noticeText}</div>}
            </div>
            <span className="demo-pill">{t.demo}</span>
          </div>
        </header>

        <main className="content-area" id="main-content">
          <div className="prototype-banner" role="note">
            <span className="banner-mark" aria-hidden="true">i</span>
            <div><strong>{t.noAuth}</strong><p>{t.noApi}</p></div>
          </div>
          {announcement && <p className="sr-only" role="status" aria-live="polite">{announcement}</p>}

          {section === "overview" ? (
            <section className="page-section" aria-labelledby="overview-title">
              <div className="page-heading">
                <div><p className="eyebrow">{t.overview}</p><h1 id="overview-title">{t.overviewTitle}</h1><p className="page-lead">{t.overviewIntro}</p></div>
                <span className="state-chip"><span className="status-dot" />{t.systemStatus}</span>
              </div>
              <div className="overview-grid">
                <article className="surface-card overview-card">
                  <div className="card-icon purple"><Icon name="catalog" /></div>
                  <div><p className="card-kicker">{t.catalog}</p><h2>{locale === "ru" ? "Доменный экран подготовлен" : "Домендік экран дайындалды"}</h2><p>{t.overviewStatus}</p></div>
                  <button className="text-action" onClick={() => setSection("catalog")}>{locale === "ru" ? "Открыть пустой каталог" : "Бос каталогты ашу"} <span aria-hidden="true">→</span></button>
                </article>
                <article className="surface-card boundary-card">
                  <p className="card-kicker">{t.accessTitle}</p><h2>{locale === "ru" ? "Демо не является входом" : "Демо жүйеге кіру емес"}</h2><p>{t.accessText}</p>
                  <div className="boundary-tags"><span>OIDC · {locale === "ru" ? "не подключён" : "қосылмаған"}</span><span>API · {locale === "ru" ? "не подключён" : "қосылмаған"}</span></div>
                </article>
              </div>
              <p className="workspace-footnote">{t.footer}</p>
            </section>
          ) : (
            <section className="page-section" aria-labelledby="catalog-title">
              <div className="page-heading">
                <div><p className="eyebrow">{t.sectionLabel} / {t.catalog}</p><h1 id="catalog-title">{t.catalogTitle}</h1><p className="page-lead">{t.catalogIntro}</p></div>
                <span className="state-chip">{locale === "ru" ? "Нет данных" : "Дерек жоқ"}</span>
              </div>
              <div className="surface-card catalog-card">
                <div className="catalog-toolbar">
                  <div className="search-field">
                    <span aria-hidden="true" className="search-glyph">⌕</span>
                    <input aria-label={t.search} placeholder={t.searchPlaceholder} value={query} onChange={(event) => setQuery(event.target.value)} />
                    {query && <button type="button" className="clear-search" aria-label={locale === "ru" ? "Очистить запрос" : "Сұрауды тазарту"} onClick={() => setQuery("")}>×</button>}
                  </div>
                  <span className="catalog-count">{locale === "ru" ? "0 записей" : "0 жазба"}</span>
                </div>
                <p className="search-help">{t.searchHelp}</p>
                <div className="empty-state" role="status">
                  <div className="empty-illustration" aria-hidden="true"><span /><span /><span /></div>
                  <h2>{t.emptyTitle}</h2><p>{t.emptyText}</p>
                  {query && <small>{locale === "ru" ? "Текст запроса не отправлен и не сохранён." : "Сұрау мәтіні жіберілген жоқ және сақталмайды."}</small>}
                </div>
                <p className="table-contract-note">{t.columns}</p>
              </div>
              <p className="workspace-footnote">{t.footer}</p>
            </section>
          )}
        </main>
      </div>
    </div>
  );
}
