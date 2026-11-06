import Link from "next/link";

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
  return (
    <main className="entry-page">
      <a className="skip-link" href="#entry-content">Перейти к содержимому</a>
      <section className="entry-panel" id="entry-content" aria-labelledby="entry-title">
        <div className="brand-lockup">
          <BrandMark />
          <span>SIMA</span>
        </div>
        <p className="eyebrow">СИСТЕМА УПРАВЛЕНИЯ ПОСТАВКАМИ</p>
        <h1 id="entry-title">Порядок в поставках<br /><em>начинается здесь.</em></h1>
        <p className="entry-description">
          Единое рабочее пространство для каталога, закупок и контроля данных — с понятными этапами и проверяемыми действиями.
        </p>
        <div className="entry-actions">
          <button className="button button-disabled" type="button" disabled aria-describedby="sso-status">
            Войти через SSO
          </button>
          <p id="sso-status" className="muted small">
            Провайдер OIDC и браузерный вход ещё не подключены.
          </p>
          <Link className="button button-primary" href="/workspace">
            Перейти к рабочей области <span aria-hidden="true">→</span>
          </Link>
          <p className="muted small demo-warning">
            Только интерфейсный просмотр. Без настроенного OIDC-входа рабочие данные и организации не будут показаны.
          </p>
        </div>
        <p className="entry-footnote">CP-009 · адаптивный веб-каркас</p>
      </section>

      <aside className="entry-visual" aria-label="Схема готовности SIMA">
        <div className="visual-orbit orbit-one" />
        <div className="visual-orbit orbit-two" />
        <div className="visual-glow" />
        <div className="visual-content">
          <span className="visual-kicker">SIMA / WORKSPACE</span>
          <h2>Ясная структура.<br /><span>Проверяемый доступ.</span></h2>
          <p>Интерфейс готовится отдельно от провайдера входа и доменных операций.</p>
          <div className="readiness-flow" aria-label="Состояние компонентов">
            <div className="readiness-node ready">
              <span className="node-symbol" aria-hidden="true">✓</span>
              <span><strong>Интерфейс</strong><small>каркас CP-009</small></span>
              <span className="node-state">готовится</span>
            </div>
            <div className="readiness-line" />
            <div className="readiness-node pending">
              <span className="node-symbol" aria-hidden="true">·</span>
              <span><strong>Вход OIDC</strong><small>провайдер не выбран</small></span>
              <span className="node-state">ожидает</span>
            </div>
            <div className="readiness-line" />
            <div className="readiness-node pending">
              <span className="node-symbol" aria-hidden="true">·</span>
              <span><strong>Каталог API</strong><small>read-only API подключается сервером</small></span>
              <span className="node-state">ожидает</span>
            </div>
          </div>
          <div className="visual-footer"><span className="pulse-dot" /> Только синтетическая демонстрация</div>
        </div>
        <div className="visual-caption">Без клиентских данных · без платежей · без AI</div>
      </aside>
    </main>
  );
}
