"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { LOCALE_STORAGE_KEY, parseLocalePreference, readLocalePreference, saveLocalePreference, type Locale } from "../locale-preference";

type Section = "overview" | "catalog" | "suppliers";
type SessionState = "loading" | "authenticated" | "unauthenticated" | "notConfigured" | "unavailable" | "apiRouteMissing";
type LoadState = "idle" | "loading" | "ready" | "error";
type ErrorCode = "notConfigured" | "unavailable" | "authenticationRequired" | "tenantUnavailable" | "permissionDenied" | "requestFailed";

type Tenant = { id: string; name: string };
type SessionPayload = { tenants: Tenant[] };
type TenantContext = { tenant_id: string; name: string };
type LegalEntity = { id: string; name: string };
type LegalEntityPayload = { tenant_id: string; legal_entities: LegalEntity[] };
type Product = {
  id: string;
  internal_code: string | null;
  name: string;
  description: string | null;
  category: { id: string; name: string } | null;
  base_unit: { code: string; label: string; symbol: string };
  gtin: string | null;
  archived: boolean;
  revision: number;
};
type ProductPayload = { tenant_id: string; products: Product[] };
type Supplier = {
  id: string;
  display_name: string;
  legal_name: string;
  registered_country_code: string;
  archived: boolean;
  revision: number;
  created_at: string;
  updated_at: string;
};
type SupplierPayload = { tenant_id: string; suppliers: Supplier[] };
type OfferVersion = {
  offer_id: string;
  product_id: string;
  revision: number;
  price: {
    amount: string;
    currency_code: string;
    basis: string;
    base_unit_code: string;
    package_id: string | null;
    package_base_quantity: string | null;
  };
  received_at: string | null;
  valid_from: string | null;
  valid_until: string | null;
  lead_time: { days: number; day_type: string };
  incoterms: { code: string; edition: number; named_place: string | null };
  payment_terms_source_text: string | null;
  quantity_terms: Array<{ kind: string; quantity: string; basis: string; unit_code: string }>;
};
type OfferPayload = {
  tenant_id: string;
  supplier_id: string;
  legal_entity_id: string;
  offer_versions: OfferVersion[];
  has_more: boolean;
  next_cursor: string | null;
};

class ApiRequestError extends Error {
  constructor(readonly status: number, readonly detail: string) {
    super(detail);
  }
}

async function readJson<T>(
  path: string,
  options: { tenantId?: string; signal?: AbortSignal; method?: string } = {},
): Promise<T> {
  const headers = new Headers({ Accept: "application/json" });
  if (options.tenantId) headers.set("X-SIMA-Tenant-ID", options.tenantId);
  const response = await fetch(path, {
    method: options.method ?? "GET",
    headers,
    credentials: "same-origin",
    cache: "no-store",
    signal: options.signal,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null) as { detail?: string } | null;
    throw new ApiRequestError(response.status, body?.detail ?? "api_request_failed");
  }
  if (response.status === 204) return undefined as T;
  return await response.json() as T;
}

function errorCode(error: unknown): ErrorCode {
  if (!(error instanceof ApiRequestError)) return "unavailable";
  if (error.status === 401) return "authenticationRequired";
  if (error.status === 403) return "permissionDenied";
  if (error.status === 404) return "tenantUnavailable";
  if (error.status === 503) return "notConfigured";
  return "requestFailed";
}

const dictionary = {
  ru: {
    languageName: "Қазақша", localeLabel: "Язык интерфейса",
    workspace: "Рабочее пространство", orgLabel: "Организация", chooseOrg: "Выберите организацию",
    overview: "Обзор", catalog: "Каталог", suppliers: "Поставщики", demo: "ТОЛЬКО ПРОСМОТР",
    noAuth: "Авторизованная сессия не найдена",
    apiStatusTitle: "Подключение API",
    apiRouteMissing: "Маршрут SIM API недоступен в этом окружении. Рабочие данные не загружены.",
    noSession: "Серверная сессия не найдена. Войдите через ZITADEL, чтобы открыть доступные разделы.",
    apiNotConfigured: "Серверная авторизация или API пока не настроены. Рабочие данные не загружены.",
    apiUnavailable: "Не удалось связаться с SIM API. Проверьте серверное подключение; данные не показаны.",
    retrySession: "Проверить подключение", checkingSession: "Проверяем подключение…",
    sessionLoading: "Проверяем сессию…", authenticated: "Сессия проверена сервером",
    tenantLoading: "Проверяем доступ к организации…", tenantUnavailable: "Организация недоступна для этой сессии.",
    permissionDenied: "Недостаточно разрешений для чтения этих данных.",
    requestFailed: "Не удалось загрузить данные. Повторите попытку.",
    noticeButton: "Уведомления", noticeText: "Сервис уведомлений ещё не подключён.",
    logout: "Выйти", logoutError: "Не удалось завершить сессию. Повторите попытку.",
    overviewTitle: "Рабочая среда SIM",
    overviewIntro: "Каталог и предложения доступны только после проверки сессии, организации и прав на юридическое лицо.",
    overviewNoTenant: "Выберите организацию из списка, который вернул сервер.",
    overviewNoSession: "После входа через ZITADEL здесь появятся только организации, доступные вашей серверной сессии.",
    scopeTitle: "Контекст доступа",
    scopeText: "Сервер проверяет участника и организацию при каждом запросе. Этот интерфейс не выдаёт права и не открывает запись.",
    openCatalog: "Открыть каталог", openSuppliers: "Открыть поставщиков",
    catalogTitle: "Каталог товаров",
    catalogIntro: "Только чтение каталога текущей организации. Изменения карточек пока закрыты.",
    suppliersTitle: "Поставщики",
    suppliersIntro: "Карточки поставщиков текущей организации и версии предложений в разрешённом контексте юридического лица.",
    searchCatalog: "Поиск в каталоге", searchCatalogPlaceholder: "Название, внутренний код или GTIN",
    searchSuppliers: "Поиск поставщика", searchSuppliersPlaceholder: "Название или юридическое имя",
    clearSearch: "Очистить запрос", loading: "Загрузка…", retry: "Повторить",
    product: "Товар", internalCode: "Внутренний код", category: "Категория", unit: "Базовая единица",
    gtin: "GTIN", revision: "Ревизия", status: "Состояние", archived: "В архиве",
    noProducts: "В каталоге нет записей", noProductsText: "Для выбранной организации API не вернул товары.",
    noSearchProducts: "По запросу ничего не найдено", noSearchProductsText: "Измените текст поиска или очистите запрос.",
    supplier: "Поставщик", legalName: "Юридическое наименование", country: "Страна", selectSupplier: "Выберите поставщика",
    noSuppliers: "Поставщиков пока нет", noSuppliersText: "Для выбранной организации API не вернул карточки поставщиков.",
    noSearchSuppliers: "Поставщики не найдены", noSearchSuppliersText: "Измените текст поиска или очистите запрос.",
    legalEntity: "Юридическое лицо для предложений", selectLegalEntity: "Выберите юридическое лицо",
    noLegalEntities: "Нет доступных юридических лиц", noLegalEntitiesText: "Сессия не имеет scope на юридическое лицо этой организации.",
    offerVersions: "Версии предложений", readOnly: "Только чтение",
    chooseOfferContext: "Выберите поставщика и доступное юридическое лицо, чтобы просмотреть версии предложений.",
    noOffers: "Версии предложений не найдены", noOffersText: "Для выбранной пары поставщика и юридического лица данных нет.",
    offerProduct: "Товар", price: "Цена источника", priceBasis: "Основа цены", priceBasisPackage: "Упаковка", priceBasisBaseUnit: "Базовая единица", quantityTermMinimumOrder: "Минимальный заказ", quantityTermOrderMultiple: "Кратность заказа", validFrom: "Действует с",
    leadTime: "Срок поставки", quantityTerms: "Условия количества", sourceCurrency: "Суммы показаны в исходной валюте. Конвертация не выполняется.",
    showMore: "Показать ещё", archivedLabel: "Архив", activeLabel: "Активен",
    noTenants: "У этой сессии нет доступных организаций.", notSelected: "Не выбрано",
    loadedSet: "Записи в текущей выдаче (лимит API — 100)", scopedEntities: "Доступные юридические лица",
    menuOpen: "Открыть навигацию", menuClose: "Закрыть навигацию", scrimClose: "Закрыть боковое меню", skipContent: "Перейти к основному содержимому",
    sectionLabel: "Разделы", systemStatus: "Read-only API", localeChanged: "Язык интерфейса изменён.", localeUpdatedElsewhere: "Язык интерфейса изменён в другой вкладке.",
    tenantChanged: "Контекст организации очищен. Проверяем выбранную организацию на сервере.",
    footer: "CP-009 / CP-011 · чтение через tenant-scoped API",
    login: "Войти через ZITADEL",
  },
  kk: {
    languageName: "Русский", localeLabel: "Интерфейс тілі",
    workspace: "Жұмыс кеңістігі", orgLabel: "Ұйым", chooseOrg: "Ұйымды таңдаңыз",
    overview: "Шолу", catalog: "Каталог", suppliers: "Жеткізушілер", demo: "ТЕК ОҚУ",
    noAuth: "Авторизацияланған сеанс табылмады",
    apiStatusTitle: "API қосылымы",
    apiRouteMissing: "Бұл ортада SIM API бағыты қолжетімсіз. Жұмыс деректері жүктелмеді.",
    noSession: "Серверлік сеанс табылмады. Қолжетімді бөлімдерге өту үшін ZITADEL арқылы кіріңіз.",
    apiNotConfigured: "Серверлік авторизация немесе API әлі бапталмаған. Жұмыс деректері жүктелмеді.",
    apiUnavailable: "SIM API-мен байланысу мүмкін болмады. Сервер байланысын тексеріңіз; деректер көрсетілмеді.",
    retrySession: "Қосылымды тексеру", checkingSession: "Қосылым тексерілуде…",
    sessionLoading: "Сеанс тексерілуде…", authenticated: "Сеанс серверде тексерілді",
    tenantLoading: "Ұйымға қолжетімділік тексерілуде…", tenantUnavailable: "Бұл сеанс үшін ұйым қолжетімсіз.",
    permissionDenied: "Бұл деректерді оқуға рұқсат жеткіліксіз.",
    requestFailed: "Деректер жүктелмеді. Қайталап көріңіз.",
    noticeButton: "Хабарландырулар", noticeText: "Хабарландыру қызметі әлі қосылмаған.",
    logout: "Шығу", logoutError: "Сеансты аяқтау мүмкін болмады. Қайталап көріңіз.",
    overviewTitle: "SIM жұмыс ортасы",
    overviewIntro: "Каталог пен ұсыныстар сеанс, ұйым және заңды тұлға құқықтары тексерілгеннен кейін ғана қолжетімді.",
    overviewNoTenant: "Сервер қайтарған тізімнен ұйымды таңдаңыз.",
    overviewNoSession: "ZITADEL арқылы кіргеннен кейін мұнда сервер сеансына қолжетімді ұйымдар ғана көрсетіледі.",
    scopeTitle: "Қолжетімділік контексті",
    scopeText: "Сервер әр сұрауда қатысушы мен ұйымды тексереді. Бұл интерфейс құқық бермейді және жазу әрекетін ашпайды.",
    openCatalog: "Каталогты ашу", openSuppliers: "Жеткізушілерді ашу",
    catalogTitle: "Тауарлар каталогы",
    catalogIntro: "Ағымдағы ұйым каталогын тек оқу. Карточкаларды өзгерту жабық.",
    suppliersTitle: "Жеткізушілер",
    suppliersIntro: "Ағымдағы ұйым жеткізушілері және рұқсат етілген заңды тұлға контекстіндегі ұсыныстар нұсқалары.",
    searchCatalog: "Каталогтан іздеу", searchCatalogPlaceholder: "Атауы, ішкі коды немесе GTIN",
    searchSuppliers: "Жеткізушіні іздеу", searchSuppliersPlaceholder: "Атауы немесе заңды атауы",
    clearSearch: "Сұрауды тазарту", loading: "Жүктелуде…", retry: "Қайталау",
    product: "Тауар", internalCode: "Ішкі код", category: "Санат", unit: "Негізгі өлшем бірлігі",
    gtin: "GTIN", revision: "Нұсқа", status: "Күйі", archived: "Мұрағатта",
    noProducts: "Каталогта жазба жоқ", noProductsText: "Таңдалған ұйым үшін API тауар қайтармады.",
    noSearchProducts: "Сұрау бойынша ештеңе табылмады", noSearchProductsText: "Іздеу мәтінін өзгертіңіз немесе тазалаңыз.",
    supplier: "Жеткізуші", legalName: "Заңды атауы", country: "Ел", selectSupplier: "Жеткізушіні таңдаңыз",
    noSuppliers: "Жеткізушілер әлі жоқ", noSuppliersText: "Таңдалған ұйым үшін API жеткізуші карточкаларын қайтармады.",
    noSearchSuppliers: "Жеткізушілер табылмады", noSearchSuppliersText: "Іздеу мәтінін өзгертіңіз немесе тазалаңыз.",
    legalEntity: "Ұсыныстарға арналған заңды тұлға", selectLegalEntity: "Заңды тұлғаны таңдаңыз",
    noLegalEntities: "Қолжетімді заңды тұлға жоқ", noLegalEntitiesText: "Сеанста осы ұйымның заңды тұлғасына scope жоқ.",
    offerVersions: "Ұсыныс нұсқалары", readOnly: "Тек оқу",
    chooseOfferContext: "Ұсыныс нұсқаларын көру үшін жеткізушіні және қолжетімді заңды тұлғаны таңдаңыз.",
    noOffers: "Ұсыныс нұсқалары табылмады", noOffersText: "Таңдалған жеткізуші мен заңды тұлға үшін дерек жоқ.",
    offerProduct: "Тауар", price: "Бастапқы баға", priceBasis: "Баға негізі", priceBasisPackage: "Қаптама", priceBasisBaseUnit: "Негізгі өлшем бірлігі", quantityTermMinimumOrder: "Ең аз тапсырыс", quantityTermOrderMultiple: "Тапсырыс еселігі", validFrom: "Басталу күні",
    leadTime: "Жеткізу мерзімі", quantityTerms: "Сан шарттары", sourceCurrency: "Сомалар бастапқы валютада көрсетіледі. Айырбастау жасалмайды.",
    showMore: "Тағы көрсету", archivedLabel: "Мұрағатта", activeLabel: "Белсенді",
    noTenants: "Бұл сеанс үшін қолжетімді ұйым жоқ.", notSelected: "Таңдалмаған",
    loadedSet: "Ағымдағы тізімдегі жазбалар (API шегі — 100)", scopedEntities: "Қолжетімді заңды тұлғалар",
    menuOpen: "Навигацияны ашу", menuClose: "Навигацияны жабу", scrimClose: "Бүйірлік мәзірді жабу", skipContent: "Негізгі мазмұнға өту",
    sectionLabel: "Бөлімдер", systemStatus: "Тек оқу API", localeChanged: "Интерфейс тілі өзгертілді.", localeUpdatedElsewhere: "Интерфейс тілі басқа қойындыда өзгертілді.",
    tenantChanged: "Ұйым контексті тазартылды. Таңдалған ұйым серверде тексерілуде.",
    footer: "CP-009 / CP-011 · tenant-scoped API арқылы оқу",
    login: "ZITADEL арқылы кіру",
  },
} as const;

function Icon({ name }: { name: "overview" | "catalog" | "suppliers" | "bell" | "exit" | "menu" }) {
  const common = { width: 18, height: 18, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 1.8, strokeLinecap: "round" as const, strokeLinejoin: "round" as const, "aria-hidden": true as const };
  if (name === "overview") return <svg {...common}><rect x="3" y="3" width="7" height="7" rx="1.4" /><rect x="14" y="3" width="7" height="7" rx="1.4" /><rect x="3" y="14" width="7" height="7" rx="1.4" /><rect x="14" y="14" width="7" height="7" rx="1.4" /></svg>;
  if (name === "catalog") return <svg {...common}><path d="m12 3 8.5 4.5v9L12 21l-8.5-4.5v-9L12 3Z" /><path d="m3.8 7.8 8.2 4.5 8.2-4.5M12 12.3V21" /></svg>;
  if (name === "suppliers") return <svg {...common}><circle cx="9" cy="8" r="3" /><path d="M3.5 20v-1.5a5.5 5.5 0 0 1 11 0V20M16 5.5a3 3 0 0 1 0 5.8M18 14a4.5 4.5 0 0 1 2.5 4.1V20" /></svg>;
  if (name === "bell") return <svg {...common}><path d="M18 9a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4" /></svg>;
  if (name === "exit") return <svg {...common}><path d="M10 17l5-5-5-5M15 12H3M12 3h6a3 3 0 0 1 3 3v12a3 3 0 0 1-3 3h-6" /></svg>;
  return <svg {...common}><path d="M4 7h16M4 12h16M4 17h16" /></svg>;
}

type Dictionary = (typeof dictionary)["ru"] | (typeof dictionary)["kk"];

function priceBasisLabel(value: string, t: Dictionary) {
  if (value === "package") return t.priceBasisPackage;
  if (value === "base_unit") return t.priceBasisBaseUnit;
  return value;
}

function quantityTermLabel(value: string, t: Dictionary) {
  if (value === "minimum_order") return t.quantityTermMinimumOrder;
  if (value === "order_multiple") return t.quantityTermOrderMultiple;
  return value;
}

function quantityTermSummary(terms: OfferVersion["quantity_terms"], t: Dictionary) {
  return terms.length
    ? terms.map((term) => `${quantityTermLabel(term.kind, t)}: ${term.quantity} ${term.unit_code}`).join("; ")
    : "—";
}

function messageFor(code: ErrorCode, t: Dictionary) {
  if (code === "notConfigured") return t.apiNotConfigured;
  if (code === "authenticationRequired") return t.noSession;
  if (code === "tenantUnavailable") return t.tenantUnavailable;
  if (code === "permissionDenied") return t.permissionDenied;
  if (code === "requestFailed") return t.requestFailed;
  return t.apiUnavailable;
}

export function WorkspaceShell() {
  const [locale, setLocale] = useState<Locale>("ru");
  const [section, setSection] = useState<Section>("overview");
  const [sessionState, setSessionState] = useState<SessionState>("loading");
  const [sessionRetry, setSessionRetry] = useState(0);
  const sessionCheckInFlightRef = useRef(false);
  const [tenants, setTenants] = useState<Tenant[]>([]);
  const [selectedTenantId, setSelectedTenantId] = useState("");
  const [tenantName, setTenantName] = useState("");
  const [tenantState, setTenantState] = useState<LoadState>("idle");
  const [tenantError, setTenantError] = useState<ErrorCode | null>(null);
  const [legalEntities, setLegalEntities] = useState<LegalEntity[]>([]);
  const [selectedLegalEntityId, setSelectedLegalEntityId] = useState("");
  const [products, setProducts] = useState<Product[]>([]);
  const [productState, setProductState] = useState<LoadState>("idle");
  const [productError, setProductError] = useState<ErrorCode | null>(null);
  const [productQuery, setProductQuery] = useState("");
  const [productRefresh, setProductRefresh] = useState(0);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [supplierState, setSupplierState] = useState<LoadState>("idle");
  const [supplierError, setSupplierError] = useState<ErrorCode | null>(null);
  const [supplierQuery, setSupplierQuery] = useState("");
  const [supplierRefresh, setSupplierRefresh] = useState(0);
  const [selectedSupplierId, setSelectedSupplierId] = useState("");
  const [offers, setOffers] = useState<OfferVersion[]>([]);
  const [offerState, setOfferState] = useState<LoadState>("idle");
  const [offerError, setOfferError] = useState<ErrorCode | null>(null);
  const [offerHasMore, setOfferHasMore] = useState(false);
  const [offerCursor, setOfferCursor] = useState<string | null>(null);
  const [offerLoadingMore, setOfferLoadingMore] = useState(false);
  const [offerRefresh, setOfferRefresh] = useState(0);
  const [menuOpen, setMenuOpen] = useState(false);
  const mobileMenuToggleRef = useRef<HTMLButtonElement | null>(null);
  const [noticeOpen, setNoticeOpen] = useState(false);
  const [announcement, setAnnouncement] = useState("");
  const [logoutError, setLogoutError] = useState(false);
  const offerContextRef = useRef("");
  offerContextRef.current = selectedTenantId + "|" + selectedSupplierId + "|" + selectedLegalEntityId;
  const t = dictionary[locale];

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  useEffect(() => {
    setLocale(readLocalePreference());
  }, []);

  useEffect(() => {
    function syncLocale(event: StorageEvent) {
      if (event.key !== LOCALE_STORAGE_KEY && event.key !== null) return;
      const nextLocale = parseLocalePreference(event.newValue);
      setLocale(nextLocale);
      setAnnouncement(dictionary[nextLocale].localeUpdatedElsewhere);
    }

    window.addEventListener("storage", syncLocale);
    return () => window.removeEventListener("storage", syncLocale);
  }, []);

  useEffect(() => {
    let active = true;
    sessionCheckInFlightRef.current = true;
    setSessionState("loading");
    void readJson<SessionPayload>("/v1/auth/session").then((payload) => {
      if (!Array.isArray(payload.tenants) || payload.tenants.some((tenant) => !tenant.id || !tenant.name)) {
        throw new Error("invalid_session_payload");
      }
      if (!active) return;
      setTenants(payload.tenants);
      setSessionState("authenticated");
    }).catch((error: unknown) => {
      if (!active) return;
      setTenants([]);
      if (error instanceof ApiRequestError && error.status === 401) {
        setSessionState("unauthenticated");
      } else if (error instanceof ApiRequestError && error.status === 404) {
        setSessionState("apiRouteMissing");
      } else if (error instanceof ApiRequestError && error.status === 503) {
        setSessionState("notConfigured");
      } else {
        setSessionState("unavailable");
      }
    }).finally(() => {
      if (active) sessionCheckInFlightRef.current = false;
    });
    return () => { active = false; };
  }, [sessionRetry]);

  useEffect(() => {
    if (!selectedTenantId || sessionState !== "authenticated") {
      setTenantState("idle");
      return;
    }
    const controller = new AbortController();
    let active = true;
    const tenantId = selectedTenantId;
    setTenantState("loading");
    setTenantError(null);
    setTenantName("");
    setLegalEntities([]);
    setSelectedLegalEntityId("");
    setProducts([]);
    setSuppliers([]);
    setSelectedSupplierId("");
    setOffers([]);
    setOfferCursor(null);
    setOfferHasMore(false);
    void Promise.all([
      readJson<TenantContext>("/v1/tenant-context", { tenantId, signal: controller.signal }),
      readJson<LegalEntityPayload>("/v1/legal-entities", { tenantId, signal: controller.signal }),
    ]).then(([context, entities]) => {
      if (!active) return;
      if (context.tenant_id !== tenantId || entities.tenant_id !== tenantId) {
        throw new ApiRequestError(404, "tenant_context_mismatch");
      }
      setTenantName(context.name);
      setLegalEntities(entities.legal_entities);
      setTenantState("ready");
    }).catch((error: unknown) => {
      if (!active || (error instanceof Error && error.name === "AbortError")) return;
      const code = errorCode(error);
      setTenantError(code);
      setTenantState("error");
      setTenantName("");
      setLegalEntities([]);
      if (code === "authenticationRequired") expireSession();
    });
    return () => { active = false; controller.abort(); };
  }, [selectedTenantId, sessionState]);

  useEffect(() => {
    if (!selectedTenantId || tenantState !== "ready") {
      setProducts([]);
      setProductState("idle");
      return;
    }
    const controller = new AbortController();
    let active = true;
    const params = new URLSearchParams({ limit: "100" });
    if (productQuery.trim()) params.set("q", productQuery.trim());
    const tenantId = selectedTenantId;
    setProductState("loading");
    setProductError(null);
    void readJson<ProductPayload>("/v1/catalog/products?" + params.toString(), { tenantId, signal: controller.signal })
      .then((payload) => {
        if (!active) return;
        if (payload.tenant_id !== tenantId) throw new ApiRequestError(404, "tenant_context_mismatch");
        setProducts(payload.products);
        setProductState("ready");
      }).catch((error: unknown) => {
        if (!active || (error instanceof Error && error.name === "AbortError")) return;
        const code = errorCode(error);
        setProductError(code);
        setProducts([]);
        setProductState("error");
        if (code === "authenticationRequired") {
          setSessionState("unauthenticated");
          setTenants([]);
          setSelectedTenantId("");
        }
      });
    return () => { active = false; controller.abort(); };
  }, [selectedTenantId, tenantState, productQuery, productRefresh]);

  useEffect(() => {
    if (!selectedTenantId || tenantState !== "ready") {
      setSuppliers([]);
      setSupplierState("idle");
      return;
    }
    const controller = new AbortController();
    let active = true;
    const params = new URLSearchParams({ limit: "100" });
    if (supplierQuery.trim()) params.set("q", supplierQuery.trim());
    const tenantId = selectedTenantId;
    setSupplierState("loading");
    setSupplierError(null);
    void readJson<SupplierPayload>("/v1/suppliers?" + params.toString(), { tenantId, signal: controller.signal })
      .then((payload) => {
        if (!active) return;
        if (payload.tenant_id !== tenantId) throw new ApiRequestError(404, "tenant_context_mismatch");
        setSuppliers(payload.suppliers);
        setSupplierState("ready");
        if (selectedSupplierId && !payload.suppliers.some((supplier) => supplier.id === selectedSupplierId)) {
          setSelectedSupplierId("");
          setOffers([]);
          setOfferState("idle");
        }
      }).catch((error: unknown) => {
        if (!active || (error instanceof Error && error.name === "AbortError")) return;
        const code = errorCode(error);
        setSupplierError(code);
        setSuppliers([]);
        setSupplierState("error");
        if (code === "authenticationRequired") {
          setSessionState("unauthenticated");
          setTenants([]);
          setSelectedTenantId("");
        }
      });
    return () => { active = false; controller.abort(); };
  }, [selectedTenantId, tenantState, supplierQuery, supplierRefresh]);

  useEffect(() => {
    if (!selectedTenantId || tenantState !== "ready" || !selectedSupplierId || !selectedLegalEntityId) {
      setOffers([]);
      setOfferState("idle");
      setOfferCursor(null);
      setOfferHasMore(false);
      return;
    }
    const controller = new AbortController();
    let active = true;
    const tenantId = selectedTenantId;
    const path = "/v1/suppliers/" + encodeURIComponent(selectedSupplierId) +
      "/legal-entities/" + encodeURIComponent(selectedLegalEntityId) + "/offer-versions?limit=50";
    setOfferState("loading");
    setOfferError(null);
    void readJson<OfferPayload>(path, { tenantId, signal: controller.signal }).then((payload) => {
      if (!active) return;
      if (payload.tenant_id !== tenantId || payload.supplier_id !== selectedSupplierId ||
          payload.legal_entity_id !== selectedLegalEntityId) {
        throw new ApiRequestError(404, "offer_context_mismatch");
      }
      setOffers(payload.offer_versions);
      setOfferHasMore(payload.has_more);
      setOfferCursor(payload.next_cursor);
      setOfferState("ready");
    }).catch((error: unknown) => {
      if (!active || (error instanceof Error && error.name === "AbortError")) return;
      const code = errorCode(error);
      setOfferError(code);
      setOffers([]);
      setOfferState("error");
      if (code === "authenticationRequired") expireSession();
    });
    return () => { active = false; controller.abort(); };
  }, [selectedTenantId, tenantState, selectedSupplierId, selectedLegalEntityId, offerRefresh]);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        const restoreMobileMenuFocus = menuOpen && window.matchMedia("(max-width: 820px)").matches;
        setMenuOpen(false);
        setNoticeOpen(false);
        if (restoreMobileMenuFocus) {
          window.requestAnimationFrame(() => mobileMenuToggleRef.current?.focus());
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [menuOpen]);

  function switchTenant(nextTenantId: string) {
    offerContextRef.current = nextTenantId + "||";
    setSelectedTenantId(nextTenantId);
    setTenantName("");
    setTenantState(nextTenantId ? "loading" : "idle");
    setTenantError(null);
    setLegalEntities([]);
    setSelectedLegalEntityId("");
    setProducts([]);
    setProductState("idle");
    setProductQuery("");
    setProductError(null);
    setSuppliers([]);
    setSupplierState("idle");
    setSupplierQuery("");
    setSupplierError(null);
    setSelectedSupplierId("");
    setOffers([]);
    setOfferState("idle");
    setOfferError(null);
    setOfferCursor(null);
    setOfferHasMore(false);
    setOfferLoadingMore(false);
    setAnnouncement(t.tenantChanged);
    setMenuOpen(false);
  }

  function chooseSupplier(id: string) {
    offerContextRef.current = selectedTenantId + "|" + id + "|" + selectedLegalEntityId;
    setSelectedSupplierId(id);
    setOffers([]);
    setOfferState("idle");
    setOfferError(null);
    setOfferCursor(null);
    setOfferHasMore(false);
  }

  function chooseLegalEntity(id: string) {
    offerContextRef.current = selectedTenantId + "|" + selectedSupplierId + "|" + id;
    setSelectedLegalEntityId(id);
    setOffers([]);
    setOfferState("idle");
    setOfferError(null);
    setOfferCursor(null);
    setOfferHasMore(false);
  }

  function changeLocale() {
    const nextLocale = locale === "ru" ? "kk" : "ru";
    setLocale(nextLocale);
    saveLocalePreference(nextLocale);
    setAnnouncement(t.localeChanged);
  }

  function selectNavigationSection(next: Section) {
    setSection(next);
    setMenuOpen(false);
    if (window.matchMedia("(max-width: 820px)").matches) {
      window.requestAnimationFrame(() => {
        document.getElementById(`${next}-title`)?.focus();
      });
    }
  }

  function expireSession() {
    offerContextRef.current = "";
    setSessionState("unauthenticated");
    setTenants([]);
    setSelectedTenantId("");
    setTenantName("");
    setTenantState("idle");
    setLegalEntities([]);
    setProducts([]);
    setSuppliers([]);
    setSelectedSupplierId("");
    setSelectedLegalEntityId("");
    setOffers([]);
    setAnnouncement(t.noSession);
  }

  function retrySessionCheck() {
    if (sessionCheckInFlightRef.current) return;
    sessionCheckInFlightRef.current = true;
    offerContextRef.current = "";
    setSessionState("loading");
    setTenants([]);
    setSelectedTenantId("");
    setTenantName("");
    setTenantState("idle");
    setTenantError(null);
    setLegalEntities([]);
    setSelectedLegalEntityId("");
    setProducts([]);
    setProductState("idle");
    setProductError(null);
    setProductQuery("");
    setSuppliers([]);
    setSupplierState("idle");
    setSupplierError(null);
    setSupplierQuery("");
    setSelectedSupplierId("");
    setOffers([]);
    setOfferState("idle");
    setOfferError(null);
    setOfferHasMore(false);
    setOfferCursor(null);
    setOfferLoadingMore(false);
    setAnnouncement(t.checkingSession);
    setSessionRetry((value) => value + 1);
  }

  async function logout() {
    setLogoutError(false);
    try {
      const response = await fetch("/v1/auth/logout", {
        method: "POST",
        credentials: "include",
        cache: "no-store",
      });
      if (!response.ok) throw new Error("logout_failed");
      const providerLogout = response.headers.get("X-SIMA-Logout-URL");
      expireSession();
      if (!response.ok) {
        setLogoutError(true);
        return;
      }
      window.location.assign(providerLogout || "/");
    } catch {
      expireSession();
      setLogoutError(true);
    }
  }

  async function loadMoreOffers() {
    if (!offerCursor || !selectedTenantId || !selectedSupplierId || !selectedLegalEntityId || offerLoadingMore) return;
    const contextKey = selectedTenantId + "|" + selectedSupplierId + "|" + selectedLegalEntityId;
    setOfferLoadingMore(true);
    const path = "/v1/suppliers/" + encodeURIComponent(selectedSupplierId) +
      "/legal-entities/" + encodeURIComponent(selectedLegalEntityId) +
      "/offer-versions?limit=50&after=" + encodeURIComponent(offerCursor);
    try {
      const payload = await readJson<OfferPayload>(path, { tenantId: selectedTenantId });
      if (offerContextRef.current !== contextKey) return;
      if (payload.tenant_id !== selectedTenantId || payload.supplier_id !== selectedSupplierId ||
          payload.legal_entity_id !== selectedLegalEntityId) {
        throw new ApiRequestError(404, "offer_context_mismatch");
      }
      setOffers((current) => {
        const keys = new Set(current.map((item) => item.offer_id + ":" + item.revision));
        return current.concat(payload.offer_versions.filter((item) => !keys.has(item.offer_id + ":" + item.revision)));
      });
      setOfferHasMore(payload.has_more);
      setOfferCursor(payload.next_cursor);
    } catch (error) {
      if (offerContextRef.current !== contextKey) return;
      const code = errorCode(error);
      setOfferError(code);
      if (code === "authenticationRequired") expireSession();
    } finally {
      if (offerContextRef.current === contextKey) setOfferLoadingMore(false);
    }
  }

  const sessionBadgeLabel = sessionState === "authenticated" ? t.authenticated
    : sessionState === "unauthenticated" ? t.noAuth
    : sessionState === "loading" ? t.sessionLoading : t.apiStatusTitle;
  const activeTenant = Boolean(selectedTenantId && sessionState === "authenticated" && tenantState === "ready");
  const tenantSelectValue = selectedTenantId;
  const workspaceLabel = tenantState === "ready" ? tenantName
    : selectedTenantId ? t.tenantLoading
    : sessionState === "loading" ? t.sessionLoading
    : sessionState === "authenticated" ? t.chooseOrg
    : sessionState === "unauthenticated" ? t.noAuth : t.apiStatusTitle;
  const retryingSession = sessionState === "loading" && sessionRetry > 0;
  const canRetrySession = sessionState === "unavailable" || sessionState === "notConfigured" || sessionState === "apiRouteMissing";
  const bannerText = sessionState === "loading" ? t.sessionLoading
    : sessionState === "authenticated" ? (tenantState === "loading" ? t.tenantLoading : t.authenticated)
    : sessionState === "notConfigured" ? t.apiNotConfigured
    : sessionState === "apiRouteMissing" ? t.apiRouteMissing
    : sessionState === "unavailable" ? t.apiUnavailable : t.noSession;
  const bannerTitle = sessionState === "authenticated"
    ? (tenantState === "loading" ? t.tenantLoading : t.authenticated)
    : sessionState === "unauthenticated" ? t.noAuth
    : sessionState === "loading" ? t.sessionLoading : t.apiStatusTitle;

  function renderLoadError(code: ErrorCode | null, retry: () => void) {
    if (!code) return null;
    return <div className="api-error" role="alert"><p>{messageFor(code, t)}</p><button className="button button-secondary" type="button" onClick={retry}>{t.retry}</button></div>;
  }

  function renderProductEmpty() {
    if (productState === "loading") return <div className="empty-state" role="status"><h2>{t.loading}</h2></div>;
    if (productState === "error") return renderLoadError(productError, () => setProductRefresh((value) => value + 1));
    if (!products.length) return <div className="empty-state" role="status"><h2>{productQuery.trim() ? t.noSearchProducts : t.noProducts}</h2><p>{productQuery.trim() ? t.noSearchProductsText : t.noProductsText}</p></div>;
    return null;
  }

  function renderSupplierEmpty() {
    if (supplierState === "loading") return <div className="empty-state" role="status"><h2>{t.loading}</h2></div>;
    if (supplierState === "error") return renderLoadError(supplierError, () => setSupplierRefresh((value) => value + 1));
    if (!suppliers.length) return <div className="empty-state" role="status"><h2>{supplierQuery.trim() ? t.noSearchSuppliers : t.noSuppliers}</h2><p>{supplierQuery.trim() ? t.noSearchSuppliersText : t.noSuppliersText}</p></div>;
    return null;
  }

  return (
    <div className="workspace-frame">
      <a className="skip-link" href="#main-content">{t.skipContent}</a>
      <button ref={mobileMenuToggleRef} className="mobile-menu-toggle" type="button" aria-label={menuOpen ? t.menuClose : t.menuOpen} aria-expanded={menuOpen} aria-controls="primary-navigation" onClick={() => setMenuOpen((open) => !open)}>
        <Icon name="menu" />
      </button>
      {menuOpen && <button className="nav-scrim" aria-label={t.scrimClose} onClick={() => setMenuOpen(false)} />}
      <aside className={"sidebar " + (menuOpen ? "sidebar-open" : "")} id="primary-navigation">
        <Link href="/workspace" className="brand-lockup sidebar-brand" aria-label="SIM">
          <span className="brand-mark" aria-hidden="true"><svg viewBox="0 0 36 36"><path d="M18 2.8 31.2 10.4v15.2L18 33.2 4.8 25.6V10.4L18 2.8Z" /><path d="m23.8 10.2-8.3 1.1-5.2 5.2 8.3-1.1 5.2-5.2Zm-11.6 8.1 8.3-1.1 5.2 5.2-8.3 1.1-5.2-5.2Z" /></svg></span><span>SIM</span>
        </Link>
        <div className="sidebar-caption">{t.sectionLabel}</div>
        <nav className="primary-nav" aria-label={t.sectionLabel}>
          <button className={section === "overview" ? "nav-item active" : "nav-item"} aria-current={section === "overview" ? "page" : undefined} onClick={() => selectNavigationSection("overview")}><Icon name="overview" /><span>{t.overview}</span></button>
          <button className={section === "catalog" ? "nav-item active" : "nav-item"} aria-current={section === "catalog" ? "page" : undefined} onClick={() => selectNavigationSection("catalog")}><Icon name="catalog" /><span>{t.catalog}</span></button>
          <button className={section === "suppliers" ? "nav-item active" : "nav-item"} aria-current={section === "suppliers" ? "page" : undefined} onClick={() => selectNavigationSection("suppliers")}><Icon name="suppliers" /><span>{t.suppliers}</span></button>
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-status"><span className="status-dot" /><span>{sessionBadgeLabel}</span></div>
          {sessionState === "authenticated" ? <button type="button" className="logout-link logout-button" onClick={() => void logout()}><Icon name="exit" /><span>{t.logout}</span></button> : <Link href="/v1/auth/login" className="logout-link"><Icon name="exit" /><span>{t.login}</span></Link>}
          <p className="sidebar-version">SIM · CP-011</p>
        </div>
      </aside>

      <div className="workspace-main">
        <header className="topbar">
          <div className="topbar-heading">
            <span className="topbar-kicker">{t.workspace}</span>
            <strong>{workspaceLabel}</strong>
          </div>
          <div className="topbar-actions">
            <label className="organization-picker">
              <span className="sr-only">{t.orgLabel}</span>
              <select aria-label={t.orgLabel} value={tenantSelectValue} disabled={sessionState !== "authenticated" || tenants.length === 0} onChange={(event) => switchTenant(event.target.value)}>
                <option value="">{t.chooseOrg}</option>
                {tenants.map((tenant) => <option key={tenant.id} value={tenant.id}>{tenant.name}</option>)}
              </select>
            </label>
            <button className="icon-button language-button" type="button" onClick={changeLocale} aria-label={t.localeLabel}>{t.languageName}</button>
            <div className="notice-wrap">
              <button className="icon-button notice-button" type="button" aria-label={t.noticeButton} aria-expanded={noticeOpen} aria-controls="notice-panel" onClick={() => setNoticeOpen((open) => !open)}><Icon name="bell" /></button>
              {noticeOpen && <div className="notice-panel" id="notice-panel" role="status">{t.noticeText}</div>}
            </div>
            <span className="demo-pill">{t.demo}</span>
          </div>
        </header>

        <main className="content-area" id="main-content">
          <div className={"prototype-banner " + (activeTenant ? "banner-connected" : "")}>
            <div className="prototype-banner-status" role="status" aria-live="polite" aria-busy={retryingSession}>
              <span className="banner-mark" aria-hidden="true">i</span>
              <div className="prototype-banner-copy"><strong>{bannerTitle}</strong><p>{bannerText}</p></div>
            </div>
            {(canRetrySession || retryingSession) && <button type="button" className="button button-secondary session-retry" onClick={retrySessionCheck} disabled={retryingSession} aria-label={retryingSession ? t.checkingSession : t.retrySession}>{retryingSession ? t.checkingSession : t.retrySession}</button>}
          </div>
          {logoutError && <p className="api-error-inline" role="alert">{t.logoutError}</p>}
          {tenantError && <p className="api-error-inline" role="alert">{messageFor(tenantError, t)}</p>}
          {announcement && <p className="sr-only" role="status" aria-live="polite">{announcement}</p>}

          {section === "overview" ? (
            <section className="page-section" aria-labelledby="overview-title">
              <div className="page-heading">
                <div><p className="eyebrow">{t.overview}</p><h1 id="overview-title" tabIndex={-1}>{t.overviewTitle}</h1><p className="page-lead">{t.overviewIntro}</p></div>
                <span className="state-chip"><span className="status-dot" />{t.systemStatus}</span>
              </div>
              {!activeTenant ? (
                <div className="surface-card access-card">
                  <div className="card-icon purple"><Icon name="overview" /></div>
                  <div><h2>{sessionState === "authenticated" ? t.overviewNoTenant : t.overviewNoSession}</h2><p>{t.scopeText}</p>{sessionState === "authenticated" && tenants.length === 0 && <p className="empty-inline">{t.noTenants}</p>}</div>
                </div>
              ) : (
                <div className="overview-grid">
                  <article className="surface-card overview-card">
                    <div className="card-icon purple"><Icon name="catalog" /></div>
                    <div><p className="card-kicker">{tenantName}</p><h2>{t.loadedSet}</h2><p>{t.catalog}: {productState === "ready" ? products.length : "—"} · {t.suppliers}: {supplierState === "ready" ? suppliers.length : "—"} · {t.scopedEntities}: {legalEntities.length}</p></div>
                    <div className="overview-actions"><button className="text-action" onClick={() => setSection("catalog")}>{t.openCatalog} <span aria-hidden="true">→</span></button><button className="text-action" onClick={() => setSection("suppliers")}>{t.openSuppliers} <span aria-hidden="true">→</span></button></div>
                  </article>
                  <article className="surface-card boundary-card"><p className="card-kicker">{t.scopeTitle}</p><h2>{tenantName}</h2><p>{t.scopeText}</p><div className="boundary-tags"><span>{t.authenticated}</span><span>{t.readOnly}</span></div></article>
                </div>
              )}
              <p className="workspace-footnote">{t.footer}</p>
            </section>
          ) : section === "catalog" ? (
            <section className="page-section" aria-labelledby="catalog-title">
              <div className="page-heading"><div><p className="eyebrow">{t.sectionLabel} / {t.catalog}</p><h1 id="catalog-title" tabIndex={-1}>{t.catalogTitle}</h1><p className="page-lead">{t.catalogIntro}</p></div><span className="state-chip">{t.readOnly}</span></div>
              {!activeTenant ? (
                <div className="surface-card empty-state"><h2>{sessionState === "authenticated" ? t.overviewNoTenant : t.noSession}</h2><p>{sessionState === "authenticated" && tenants.length === 0 ? t.noTenants : t.scopeText}</p></div>
              ) : (
                <div className="surface-card catalog-card">
                  <div className="catalog-toolbar"><div className="search-field"><span aria-hidden="true" className="search-glyph">⌕</span><input aria-label={t.searchCatalog} placeholder={t.searchCatalogPlaceholder} value={productQuery} onChange={(event) => setProductQuery(event.target.value)} />{productQuery && <button type="button" className="clear-search" aria-label={t.clearSearch} onClick={() => setProductQuery("")}>×</button>}</div><span className="catalog-count">{productState === "ready" ? products.length : "—"}</span></div>
                  {renderProductEmpty()}
                  {productState === "ready" && products.length > 0 && <>
                    <div className="data-table-wrap desktop-records"><table className="data-table"><thead><tr><th>{t.product}</th><th>{t.internalCode}</th><th>{t.category}</th><th>{t.unit}</th><th>{t.gtin}</th><th>{t.revision}</th></tr></thead><tbody>{products.map((product) => <tr key={product.id}><td><strong>{product.name}</strong>{product.archived && <span className="record-badge">{t.archivedLabel}</span>}</td><td>{product.internal_code || "—"}</td><td>{product.category?.name || "—"}</td><td>{product.base_unit.label} ({product.base_unit.symbol})</td><td>{product.gtin || "—"}</td><td>{product.revision}</td></tr>)}</tbody></table></div>
                    <ul className="mobile-record-list">{products.map((product) => <li className="record-card" key={product.id}><strong>{product.name}</strong><span>{t.internalCode}: {product.internal_code || "—"}</span><span>{t.category}: {product.category?.name || "—"}</span><span>{t.unit}: {product.base_unit.label} ({product.base_unit.symbol})</span><span>{t.gtin}: {product.gtin || "—"} · {t.revision}: {product.revision}</span></li>)}</ul>
                  </>}
                </div>
              )}
              <p className="workspace-footnote">{t.footer}</p>
            </section>
          ) : (
            <section className="page-section" aria-labelledby="suppliers-title">
              <div className="page-heading"><div><p className="eyebrow">{t.sectionLabel} / {t.suppliers}</p><h1 id="suppliers-title" tabIndex={-1}>{t.suppliersTitle}</h1><p className="page-lead">{t.suppliersIntro}</p></div><span className="state-chip">{t.readOnly}</span></div>
              {!activeTenant ? (
                <div className="surface-card empty-state"><h2>{sessionState === "authenticated" ? t.overviewNoTenant : t.noSession}</h2><p>{sessionState === "authenticated" && tenants.length === 0 ? t.noTenants : t.scopeText}</p></div>
              ) : (
                <div className="supplier-layout">
                  <div className="surface-card catalog-card">
                    <div className="catalog-toolbar"><div className="search-field"><span aria-hidden="true" className="search-glyph">⌕</span><input aria-label={t.searchSuppliers} placeholder={t.searchSuppliersPlaceholder} value={supplierQuery} onChange={(event) => { setSupplierQuery(event.target.value); chooseSupplier(""); }} />{supplierQuery && <button type="button" className="clear-search" aria-label={t.clearSearch} onClick={() => { setSupplierQuery(""); chooseSupplier(""); }}>×</button>}</div><span className="catalog-count">{supplierState === "ready" ? suppliers.length : "—"}</span></div>
                    {renderSupplierEmpty()}
                    {supplierState === "ready" && suppliers.length > 0 && <div className="supplier-list" aria-label={t.suppliers}>{suppliers.map((supplier) => <button className={"supplier-choice " + (selectedSupplierId === supplier.id ? "selected" : "")} type="button" key={supplier.id} aria-pressed={selectedSupplierId === supplier.id} onClick={() => chooseSupplier(supplier.id)}><span className="supplier-avatar" aria-hidden="true">{supplier.display_name.slice(0, 1).toUpperCase()}</span><span className="supplier-copy"><strong>{supplier.display_name}</strong><small>{supplier.legal_name} · {supplier.registered_country_code}</small></span><span className="record-badge">{supplier.archived ? t.archivedLabel : t.activeLabel}</span></button>)}</div>}
                  </div>
                  <div className="surface-card catalog-card offer-card">
                    <div className="offer-heading"><div><p className="card-kicker">{t.offerVersions}</p><h2>{t.readOnly}</h2></div></div>
                    {legalEntities.length === 0 && tenantState === "ready" ? <div className="empty-state compact-empty"><h3>{t.noLegalEntities}</h3><p>{t.noLegalEntitiesText}</p></div> : <>
                      <label className="context-select"><span>{t.legalEntity}</span><select aria-label={t.legalEntity} value={selectedLegalEntityId} onChange={(event) => chooseLegalEntity(event.target.value)}><option value="">{t.selectLegalEntity}</option>{legalEntities.map((entity) => <option key={entity.id} value={entity.id}>{entity.name}</option>)}</select></label>
                      <label className="context-select"><span>{t.supplier}</span><select aria-label={t.selectSupplier} value={selectedSupplierId} onChange={(event) => chooseSupplier(event.target.value)}><option value="">{t.selectSupplier}</option>{suppliers.map((supplier) => <option key={supplier.id} value={supplier.id}>{supplier.display_name}</option>)}</select></label>
                      <p className="search-help">{t.sourceCurrency}</p>
                      {!selectedLegalEntityId || !selectedSupplierId ? <div className="empty-state compact-empty"><h3>{t.chooseOfferContext}</h3></div>
                        : offerState === "loading" ? <div className="empty-state compact-empty" role="status"><h3>{t.loading}</h3></div>
                        : offerState === "error" ? renderLoadError(offerError, () => setOfferRefresh((value) => value + 1))
                        : offerState === "ready" && offers.length === 0 ? <div className="empty-state compact-empty" role="status"><h3>{t.noOffers}</h3><p>{t.noOffersText}</p></div>
                        : offerState === "ready" && <>
                          <div className="data-table-wrap desktop-records"><table className="data-table"><thead><tr><th>{t.offerProduct}</th><th>{t.price}</th><th>{t.priceBasis}</th><th>{t.validFrom}</th><th>{t.leadTime}</th><th>{t.quantityTerms}</th></tr></thead><tbody>{offers.map((offer) => <tr key={offer.offer_id + ":" + offer.revision}><td>{products.find((product) => product.id === offer.product_id)?.name || (offer.product_id ? "ID " + offer.product_id.slice(0, 8) : "—")}<small className="table-secondary"> · r{offer.revision}</small></td><td><strong>{offer.price.amount} {offer.price.currency_code}</strong></td><td>{priceBasisLabel(offer.price.basis, t)} / {offer.price.base_unit_code}{offer.price.package_base_quantity ? " × " + offer.price.package_base_quantity : ""}</td><td>{offer.valid_from || "—"}</td><td>{offer.lead_time.days} {locale === "ru" ? "дн." : "күн"}</td><td>{offer.quantity_terms.length ? offer.quantity_terms.map((term, index) => <span key={term.kind + index}>{quantityTermLabel(term.kind, t)}: {term.quantity} {term.unit_code}{index + 1 < offer.quantity_terms.length ? "; " : ""}</span>) : "—"}</td></tr>)}</tbody></table></div>
                          <ul className="mobile-record-list">{offers.map((offer) => <li className="record-card" key={offer.offer_id + ":" + offer.revision}><strong>{products.find((product) => product.id === offer.product_id)?.name || "ID " + offer.product_id.slice(0, 8)} · r{offer.revision}</strong><span>{t.price}: {offer.price.amount} {offer.price.currency_code}</span><span>{t.priceBasis}: {priceBasisLabel(offer.price.basis, t)} / {offer.price.base_unit_code}</span><span>{t.quantityTerms}: {quantityTermSummary(offer.quantity_terms, t)}</span><span>{t.validFrom}: {offer.valid_from || "—"} · {t.leadTime}: {offer.lead_time.days}</span></li>)}</ul>
                          {offerHasMore && <button className="button button-secondary load-more" type="button" disabled={offerLoadingMore} onClick={() => void loadMoreOffers()}>{offerLoadingMore ? t.loading : t.showMore}</button>}
                        </>}
                    </>}
                  </div>
                </div>
              )}
              <p className="workspace-footnote">{t.footer}</p>
            </section>
          )}
        </main>
      </div>
    </div>
  );
}
