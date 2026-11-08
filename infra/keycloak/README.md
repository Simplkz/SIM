# Локальный Keycloak для SIM

Этот профиль предназначен только для синтетической локальной проверки Authorization Code Flow + PKCE S256. Он не является готовой production-конфигурацией и не подключает реальные данные SIM или 1С.

## Что поднимается

- Keycloak 26.8.2 (quay.io/keycloak/keycloak:26.8.2) с отдельной PostgreSQL 16.15 базой и постоянным локальным volume.
- Realm sim-dev, публичный OIDC-клиент sim-web, обязательный PKCE S256 и один синтетический пользователь.
- Keycloak опубликован только на 127.0.0.1:8080; порт PostgreSQL Keycloak наружу не публикуется.
- SIM API использует существующую таблицу серверных сессий и действующие tenant/membership/RLS проверки. Новые роли, разрешения или миграции не добавляются.

Версия образа закреплена. Параметры контейнера и импорта realm сверены с [официальной документацией Keycloak Containers](https://www.keycloak.org/server/containers) и [инструкцией Keycloak Docker](https://www.keycloak.org/getting-started/getting-started-docker).

## Запуск в PowerShell

В корне репозитория выполните:

~~~powershell
Copy-Item .env.example .env
docker compose --profile keycloak up -d db keycloak-db keycloak
docker compose --profile migration run --rm migrate upgrade head
Get-Content infra/keycloak/seed-synthetic-membership.sql | docker compose exec -T db psql -v ON_ERROR_STOP=1 -U sima -d sima
docker compose up -d api
$env:SIMA_API_ORIGIN = "http://127.0.0.1:8000"
Push-Location apps/web
npm ci
npm run dev
~~~

Откройте http://127.0.0.1:4173/ и войдите:

- Realm: sim-dev
- Client ID: sim-web
- Username: sim.synthetic
- Password: sim_local_keycloak_only_change_me

Эта запись и пароль синтетические и предназначены только для локального realm. Они не должны использоваться вне loopback-разработки. Администратор Keycloak — отдельная локальная учётная запись; её значения берутся из локального .env.

Логин создаёт только аутентифицированную SIM-сессию. Членство в синтетической организации заранее задаёт явный SQL fixture. Keycloak-группы и роли не превращаются в SIM permissions. Если у пользователя нет membership, вход успешен, но организация и рабочие данные не показываются.

Выйдите кнопкой «Выйти». SIM сначала отзывает свою серверную сессию, затем перенаправляет в Keycloak RP-Initiated Logout с фиксированным post-logout URI. При локальном logout экран подтверждения Keycloak может зависеть от поведения realm/client; даже до подтверждения серверная SIM-сессия уже отозвана.

## Очистка

Остановить контейнеры без удаления базы и volumes:

~~~powershell
docker compose --profile keycloak stop keycloak keycloak-db
~~~

Если нужно удалить только точные синтетические строки SIM, сперва убедитесь, что подключена локальная тестовая БД SIM, затем выполните:

~~~powershell
Get-Content infra/keycloak/cleanup-synthetic-membership.sql | docker compose exec -T db psql -v ON_ERROR_STOP=1 -U sima -d sima
~~~

Команда миграционного профиля выполняет штатные Alembic-миграции; db reset и удаление volume для приложения не нужны. Cleanup SQL удаляет только фиксированные UUID из соответствующего fixture. Не применяйте его к удалённой или пользовательской базе.

## Настройки и ограничения

- Переменные OIDC_ISSUER, OIDC_CLIENT_ID, OIDC_CLIENT_SECRET, OIDC_REDIRECT_URI, OIDC_POST_LOGOUT_REDIRECT_URI и SESSION_SECRET перечислены в .env.example. Для локального public client секрет пустой; в confidential-конфигурации secret передаётся только серверу через секретное хранилище.
- Challenge/state и PKCE verifier находятся в короткоживущих HttpOnly cookies. ID token обменивается и проверяется сервером; браузеру выдаётся только непрозрачный HttpOnly session cookie. Токены не записываются в localStorage.
- API проверяет подпись RS256, issuer, audience, authorized party, срок и nonce; challenge одноразовый. Все каталожные запросы дальше проходят существующую session, membership, legal-entity и RLS проверку.
- Logout отзывает локальную SIM-сессию. Back-channel logout при отзыве сессии администратором IdP и refresh-token flow не реализованы.
- API контейнер запускается с отключённым Uvicorn access log: callback URL несёт одноразовые code/state в query string. Синтетический тест проверяет, что application auth events не содержат code, state, nonce, PKCE verifier, ID/session token или challenge cookie. Внешние ingress/proxy access logs должны отдельно исключать query callback URL; их фактическая конфигурация не проверена.
- В API пишутся content-free события login success/failure и local logout без email или subject. Это не заменяет долговременный аудит: CP-002 retention и CP-003 эксплуатационная инфраструктура остаются открытыми.
- Full G0 остаётся **NOT PASSED**; M2 Runtime остаётся **BLOCKED**. Настоящая 1С, реальные данные, Preview, staging и production не подключаются.
