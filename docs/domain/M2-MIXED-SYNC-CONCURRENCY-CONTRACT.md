# M2 mixed full/delta concurrency contract — synthetic only

**Status:** proposed contract for the local in-memory M2 simulator. It does not establish source-specific 1C behavior, close the M2 runtime evidence gate, or authorize an adapter.

## Scope and assumptions

A single `SyntheticSyncEngine` serializes calls with its per-engine lock. For two calls started concurrently, the execution order is the order in which each call enters that critical section; thread start time is not an ordering guarantee. Tests must force each order with events/barriers instead of relying on scheduler timing.

Delta sync reads the current opaque cursor only after it owns the lock. If no committed full snapshot exists at that point, it fails with `full_sync_required`, leaves records/checkpoint/last-success unchanged, and retains one failure diagnostic.

A successful operation publishes its staged records and checkpoint together. A failed operation publishes neither and leaves the previously committed state intact.

## Checkpoint rules

- Cursors and snapshot IDs are opaque. Production code must not compare them lexically or infer ordering from their string values.
- A completed full snapshot commits its snapshot ID together with the exact `checkpoint_after` returned for that snapshot.
- Replaying the same already-committed `snapshot_id` is idempotent. If a delta has advanced the cursor since that snapshot was first committed, replaying the same snapshot must preserve the current delta cursor; the replay must not rewind the cursor to the snapshot's original `checkpoint_after`.
- A full snapshot with a different ID establishes a new snapshot/cursor pair only after full validation completes. Since the IDs/cursors are opaque, this synthetic core cannot determine whether a different snapshot is newer or older. Such ordering requires a source-defined contract and remains unresolved for any real adapter.
- Delta consumes the exact cursor present when its serialized turn begins and commits the exact next cursor returned by its successful pages. Failed delta attempts cannot change the cursor.

This intentionally defines a narrow no-rewind guarantee for replay of the same snapshot identity. It does not claim monotonic ordering across distinct opaque snapshot IDs.

## Deterministic mixed-call cases

Use the current synthetic fixture's lineage: full snapshot `synthetic-snapshot-001` establishes `synthetic-delta-cursor-001`; its delta advances to `synthetic-delta-cursor-002`. Run a full replay and delta concurrently after a baseline full, forcing both legal serialized orders:

1. **Full then delta:** the same-snapshot replay keeps cursor 001; delta reads 001 and commits 002.
2. **Delta then full:** delta reads 001 and commits 002; replay of the same snapshot ID must preserve 002 instead of restoring 001.

Both orders end with the same snapshot/cursor pair, six distinct logical record revisions (five baseline plus one delta revision), exactly one added delta version, and three retained run diagnostics (baseline plus both successful concurrent operations). Each concurrent operation has its own run ID. No result depends on comparing cursor text.

Test synchronization must block the first operation inside simulator fetch until the second thread is ready to call the engine, then release it. This proves both orders while still exercising concurrent callers.


## Mixed failure/success cases

Begin each case from the same successfully committed synthetic baseline (snapshot 001, delta cursor 001, five baseline revisions and its last-success timestamp). Force the first operation to enter simulator fetch and block it until the second thread is ready to call the engine. Releasing the first operation establishes the serialized order; the queued operation can inspect state before its own fetch begins.

1. **Full fails, then delta succeeds.** Make a later full page fail validation after an earlier page has staged records. Before the queued delta fetches, records, snapshot/cursor pair, and last-success timestamp must exactly equal the baseline. The failed full run publishes zero rows and no checkpoint advance, but retains its failure diagnostic. The delta then reads cursor 001, commits the fixture delta revision once, and advances to cursor 002. Final state is baseline plus that single delta revision; history contains baseline, failed full, successful delta with unique run IDs.
2. **Delta fails, then full succeeds.** Make the delta stage its first page and exhaust retries on the later page. Before the queued full fetches, records, checkpoint, and last-success timestamp must exactly equal the baseline. The failed delta publishes no staged row and retains its content-free failure diagnostic. The same-snapshot full replay succeeds, adds no duplicate logical revision, and preserves cursor 001. Final state remains the five baseline revisions; history contains baseline, failed delta, successful full with unique run IDs.

In both cases the failure must not mutate committed state; the next successful operation uses the state that existed when its serialized turn began. Diagnostics for both outcomes must remain present. The expected checkpoint is asserted by exact synthetic fixture identity; tokens are not sorted or compared. This contract makes no claim about ordering of distinct snapshot IDs.


## Remaining mixed success/failure cases

Use the same committed synthetic baseline and event-gated ordering, covering the other two combinations:

1. **Full succeeds, then delta fails.** Replay the same snapshot successfully, then make delta stage its first page and exhaust retries on its later page. Immediately before delta fetches, the records/checkpoint pair must reflect the successful full replay. The failed delta must leave that state and the full replay's last-success timestamp unchanged; it publishes no staged revision, does not advance the cursor, and retains its failure diagnostic. Final history is baseline, successful full, failed delta.
2. **Delta succeeds, then full fails.** Apply the fixture delta successfully, then make a later full page fail validation after an earlier page has staged rows. Immediately before full fetches, the records include exactly the committed delta revision and the checkpoint is at the delta's returned cursor. Failed full must preserve those records, checkpoint, and delta last-success timestamp; it publishes none of its staged rows and retains its failure diagnostic. Final history is baseline, successful delta, failed full.

Each history must retain all three runs with unique IDs and correct per-run status/last-success metadata. The failing operation must report no checkpoint advance. These expectations compare exact fixture checkpoint identities only and make no ordering assumption for opaque IDs beyond the same-snapshot replay contract.


## Concurrent tenant isolation

Use two distinct tenant contexts from the synthetic registry, which must resolve to two distinct in-memory engines and simulator instances. Start both tenant scenarios together at a barrier after each has a committed baseline full snapshot.

- Tenant A executes full replay successfully, then a delta fails after staging a page and exhausting retries. Its final state remains five tenant-A baseline revisions at cursor 001; its full success and delta failure diagnostics remain in tenant A's run history.
- Tenant B executes delta successfully, then a same-snapshot full replay successfully. Its final state contains six tenant-B revisions at cursor 002; both success diagnostics remain in tenant B's history.

Each engine's queued operation must observe only that engine's state. Record tenant IDs, record versions, checkpoints, last-success timestamps and run histories are asserted separately. The shared fixture may repeat source IDs across tenants, but tenant context is supplied by the trusted engine context; test assertions must verify normalized records remain tagged to the correct tenant. Run IDs are local to each engine and must not be treated as globally unique.

### Duplicate local run IDs across tenant engines

The current simulator starts each engine's in-memory run sequence independently. Therefore, equal `run_id` values across two tenant engines are expected and are not globally unique identifiers. Their diagnostics must remain in each engine's own run history and dashboard; a reader must scope a run ID by its trusted tenant/engine context. The cross-tenant test will deliberately run matching operation counts so that successful and failed calls reuse the same local IDs across tenants, then verify each tenant retains its own modes, statuses and timestamps with no cross-contamination. This is a contract check for in-memory simulator state, not a persistence or database key design.

These checks validate in-memory separation for concurrent synthetic calls only. They do not establish database/RLS isolation or a real integration guarantee.

## Tenant diagnostic API isolation with colliding IDs

The synthetic dashboard endpoint resolves the tenant only from the verified session/membership context and exposes only that tenant engine's dashboard. The common fixture intentionally reuses the same source record IDs across tenants; neither source IDs nor engine-local run IDs identify a tenant globally.

Use a deterministic interleaving through the authenticated test API:
1. Tenant A performs full sync (local run 001, success).
2. Tenant B attempts delta before full (its local run 001, failure `full_sync_required`).
3. Tenant A performs delta (local run 002, success).
4. Tenant B performs full (its local run 002, success).

Expected API/dashboard behavior:
- Both tenant histories contain the same run ID sequence 001/002, but A's modes/statuses are full/success and delta/success; B's are delta/failed and full/success. Run summaries and last-success values remain local to the tenant selected by the verified session.
- A has six record revisions (the shared five fixture identities plus the delta revision); B has five. Their source identity sets intentionally overlap, while each returned record's `tenant_id` matches only the authenticated tenant.
- A never sees B's failed diagnostic; B never sees A's sync diagnostics or sixth revision. Dashboard `tenant_id`, record tags, checkpoint, last-success and run list are checked together.
- A session requesting a tenant it does not belong to continues to fail closed. This API test checks the in-memory registry plus test session boundary; it is not evidence of database/RLS behavior or runtime integration security.

## Session/tenant mismatch denial and no mutation

The synthetic integration dashboard and sync routes must bind the requested tenant header to the tenant returned by the authenticated session/membership context before accessing the registry or engine.

From two initialized tenants with distinct synthetic states (A has a successful full+delta history and six revisions; B has a failed delta-before-full plus successful full and five revisions), exercise both mismatch directions for both routes:
- A's session cookie with B's tenant header; and
- B's session cookie with A's tenant header.

Expected result for each mismatch: fail closed with `404 tenant_not_available`. No dashboard from the other tenant is returned, no sync operation runs, and neither tenant's records, checkpoint, last-success timestamp, or diagnostic history changes. Capture both valid tenant dashboards before the mismatched requests and assert exact equality after them. The fixture intentionally shares source identities and engine-local run IDs, so isolation must derive from trusted session/tenant binding, not identifier uniqueness.

This verifies only the synthetic FastAPI session boundary and in-memory registry. It is not a database/RLS or production authorization guarantee.

## Missing, unknown and unsuitable session denial

Both enabled synthetic routes — read-only dashboard and sync command — must complete session/membership verification before calling the tenant registry or obtaining an engine.

For the requested tenant header, the expected content-safe outcomes are:

- **No session cookie:** HTTP 401, `authentication_required`.
- **Unknown session token:** HTTP 401, `authentication_required`.
- **Known session whose membership does not include the requested tenant:** HTTP 404, `tenant_not_available`.

Apply each case to both dashboard and sync. For the unsuitable-session case, exercise both directions (session A requesting tenant B and session B requesting tenant A). Sync requests use a valid synthetic command so the test measures session authorization rather than command validation.

Seed both registry engines before negative requests with distinct histories, then record complete dashboard snapshots and engine identities. During the negative-request matrix, instrument `registry.engine_for` and require zero calls. This proves failed requests do not lazily create an engine or reach an existing one. Afterwards, compare both complete dashboards and registry keys/engine identities to their snapshots. Records, checkpoint, last-success, diagnostic history and registry membership must remain unchanged.

This is a synthetic FastAPI/session and in-memory registry contract only. It does not establish database/RLS isolation, a production identity provider, or real 1C authorization.

## Feature and session-store route gating

The synthetic endpoints are available only when the synthetic M2 feature flag is enabled in the allowed `development` or `test` environment.

Expected fail-closed behavior:

- With the feature flag disabled, both dashboard and sync are absent (HTTP 404) in every recognized environment. Route installation must not create the synthetic registry.
- Enabling the flag in `staging` or `production` is rejected by validated settings. As a defense-in-depth contract, directly constructed settings for either forbidden environment must still leave both routes absent (HTTP 404) and must not create a registry.
- In `development` or `test`, with the feature enabled but no `SessionStore`, both routes return HTTP 503 with `authentication_not_configured`. The opt-in route installation may allocate an empty in-memory registry, but the request must not call `registry.engine_for`, create an engine, or alter registry contents.

Tests exercise both dashboard and sync; sync requests use a valid command so the check isolates route gating and session-store availability. These checks cover configuration and in-memory API assembly only, not deployment configuration or production authentication.

## SessionStore outage fail-closed behavior

Use only existing session/store failure types and current HTTP handling:

- No configured `SessionStore` in an allowed development/test environment keeps the existing `503 authentication_not_configured` response (already covered by the route-gate tests).
- `SessionNotFound` remains `401 authentication_required`; `TenantNotFound` remains `404 tenant_not_available` (covered by existing synthetic session tests).
- A synthetic store failure using the existing `psycopg.OperationalError` type is not remapped in this stage. Under current FastAPI handling it produces a generic HTTP 500 response with body `Internal Server Error`; the database exception text must not appear in the response. This records current framework behavior, not a new operational SLA or a decision to use 500 instead of a future service-unavailable response.

For both dashboard and sync, a valid request that encounters the synthetic store failure must not call `registry.engine_for`, create an engine, or alter registry state. The synthetic registry object may already exist because route installation is opt-in at app construction; its engine map must remain empty. Tests use an in-memory fake store that raises before yielding a tenant context; no database is contacted.

This tests failure containment at the current synthetic session boundary only. It does not define retry policy, production error mapping, database recovery behavior, or real identity/session-store availability.

## Session transaction-exit failure before registry effects

A session store can yield a verified tenant context and still fail while its transaction context exits (for example, the existing `psycopg.OperationalError` type). Treat the session transaction as part of request authorization: its exit must succeed before either dashboard registry access or a sync operation begins.

Expected behavior for both routes when the synthetic store raises on context exit:

- HTTP 500 with the current generic body `Internal Server Error`; do not invent a new error mapping or expose exception details.
- The route must not call `registry.engine_for`; no tenant engine is created.
- Dashboard state remains unchanged. Sync must not run or publish records/checkpoint/run diagnostics, so a failed HTTP response cannot conceal a completed in-memory operation.

Test with a synthetic context manager that yields a valid tenant context and raises only during exit. This complements the existing test where the store fails before yielding. No database connection is used. The contract is limited to the current local synthetic API; it does not define production transaction recovery or retry policy.

### Observed synthetic test result

The contract was first exercised against the pre-fix API in a test-only commit (`945f8108d78d5a291c9afcb466bb19acc69cfaef`). API Actions run [42459846557](https://github.com/Simplkz/SIM/actions/runs/42459846557) ran 218 tests and failed only the new exit-failure assertion: both routes reached `registry.engine_for`, and the sync request had already created in-memory engine state before the context manager raised. This reproduces the partial-effect/HTTP-500 defect without a database-backed session or real source.

The runtime fix at `98a22efdd6179aebff049c28c499c7a27392a62e` completes session transaction exit before registry access. API Actions run [42459992649](https://github.com/Simplkz/SIM/actions/runs/42459992649) passed all **218 tests** (21.030 s). The new regression test confirms generic HTTP 500 with no exception detail, zero engine access and an empty registry engine map for both dashboard and sync.

## SessionStore failure-phase contract

Before adding the phase-specific regression test, define the expected behavior using only current exception types and route mappings. The sync request uses a valid command, so its response tests the session boundary rather than input validation. For all failures below, `registry.engine_for` must not be called and the registry must contain no tenant engine; no records, checkpoint, last-success timestamp, or run diagnostics may change.

| Failure point | Existing synthetic failure | Expected HTTP response | Engine/registry result |
|---|---|---|---|
| `tenant_transaction` entry, before yield | `SessionNotFound` | 401 `authentication_required` | No engine access or creation |
| `tenant_transaction` entry, before yield | `TenantNotFound` | 404 `tenant_not_available` | No engine access or creation |
| `tenant_transaction` entry, before yield | `psycopg.OperationalError` | Generic HTTP 500 `Internal Server Error`; exception text is hidden | No engine access or creation |
| Context body, after yield while the route consumes `context.tenant_id` | `psycopg.OperationalError` | Generic HTTP 500 `Internal Server Error`; exception text is hidden | No engine access or creation |
| Context exit, after successful yield/body | `psycopg.OperationalError` | Generic HTTP 500 `Internal Server Error`; exception text is hidden | No engine access or creation |

Entry mappings are already exercised by session/auth-failure contract tests; context-exit behavior is covered by the prior transaction-exit regression. The new synthetic case targets the gap at body consumption: a fake yielded context raises the existing `psycopg.OperationalError` when its tenant ID is read. This is a deterministic failure injection, not a claim that production `TenantContext` does so. No new error class or response mapping is introduced.

### Observed body-consumption result

The synthetic body-failure case passes at test SHA `cc5d2800cc3007137e2fc6830e3924613e597c96`: while the store has yielded context, accessing its `tenant_id` property raises the existing `psycopg.OperationalError`. The API returns generic HTTP 500 with body `Internal Server Error`, hides the synthetic error text, and never calls `registry.engine_for`; the registry engine map remains empty. API Actions [run 42461106394](https://github.com/Simplkz/SIM/actions/runs/42461106394) passed **219/219 tests** in 27.185 s. No runtime change was needed.

Together with the prior synthetic entry-failure and exit-failure tests, the stage outcomes remain: authentication/membership errors on entry map to their existing 401/404 responses, operational failures on entry/body/exit produce the existing generic 500, and every failure before successful verification/transaction exit has zero engine effects.

## Post-session engine failure contract

Scope: the request has passed `tenant_transaction` completely; only existing synthetic engine/simulator error types are injected. Use a valid tenant session and valid sync command. The expected HTTP and state behavior was recorded before API tests were added.

| Failure point | Existing synthetic error | Expected HTTP/API result | Required state and diagnostics |
|---|---|---|---|
| Engine acquisition, before dashboard/sync method starts | `IntegrationError` from the synthetic registry factory | Generic HTTP 500 `Internal Server Error`; no error detail | No engine cached; all tenant state unchanged; no run diagnostic because no engine operation began |
| Dashboard read after an engine exists | `IntegrationError` from `dashboard()` | Generic HTTP 500 `Internal Server Error`; no error detail | No records/checkpoint/last-success mutation; existing run history remains unchanged; no dashboard failure is added as a sync run |
| Sync before first simulator page is accepted | Existing bounded `SimulatorTransientError` retries become `IntegrationError("simulator_unavailable")` inside engine | HTTP 200 with `run.status="failed"` and stable content-free `error_code` | One failed run diagnostic is appended; zero records inserted; checkpoint and last-success unchanged |
| Sync after one or more pages have been staged but before commit | Existing bounded simulator transient failure after the first page | HTTP 200 with `run.status="failed"` and stable content-free `error_code` | Failed run diagnostic is appended; `inserted_records=0`; staged records are discarded; committed records, checkpoint and last-success remain unchanged |

After either handled sync failure, dashboard read must retain the failed run diagnostic and show the unchanged committed state. For an unhandled engine acquisition or dashboard-read `IntegrationError`, the API keeps the existing generic 500 behavior; no new error mapping is introduced. Tests use only synthetic fixtures/in-memory engines and existing `IntegrationError`/`SimulatorTransientError` classes. This contract does not assert rollback of an unexpected arbitrary exception occurring after the engine commit boundary; that case requires a separately defined failure contract.


### Observed post-session failure results

API Actions on code/test SHA `0fbc03c5d95aa172f8a827985bb3bc0edca7d53e`: [run 42462407236: PASS](https://github.com/Simplkz/SIM/actions/runs/42462407236), **222/222 Python tests** in 37.368 s. The push-triggered run for the same SHA [42462403836](https://github.com/Simplkz/SIM/actions/runs/42462403836) also passed. The suite verifies engine-factory failure after successful session exit (generic 500, no engine cached), dashboard-read failure (existing sync diagnostics and state preserved), sync retry exhaustion before the first accepted page, and failure after one delta page was staged. Both handled sync failures return a safe failed summary, retain one diagnostic, insert zero records, and preserve committed records/checkpoint/last-success. No runtime defect was found, so runtime code was unchanged. Web workflow was not triggered for this API/test/contract-only commit; final documentation-head checks are recorded in PR #43.


## Post-commit response delivery failure and client retry contract

Scope: after the synthetic sync engine commits records/checkpoint and appends its successful run diagnostic, the HTTP response body fails during ASGI delivery. The sync route currently accepts only a mode command and has no client idempotency key. A transport failure cannot tell the server whether the client received the response; do not claim exactly-once request semantics.

The expected results below were fixed before tests were added:

| Case | Expected engine state | Expected run diagnostics | Retry behavior |
|---|---|---|---|
| Full sync commits, response body delivery fails | The committed snapshot records and checkpoint remain committed; delivery failure does not roll them back | One successful run for the first accepted engine operation; no synthetic failed-run entry is added for transport delivery | Repeating full is a new operation. Replaying the same synthetic snapshot is record-idempotent under the existing contract, preserves the already advanced delta cursor, and adds its own successful run diagnostic with a new local run ID |
| Delta sync commits cursor 001 → 002 and one record, response body delivery fails | The inserted delta revision and cursor 002 remain committed | The original successful delta run remains in history; no transport-failure sync diagnostic is fabricated | Repeating delta is a new operation from the committed cursor 002, not a replay of the old request. The current fixture's terminal cursor page is empty, so retry adds zero records, leaves the cursor at 002, and records a separate successful run with a new local ID |

For both modes, tests inject a send failure only after the route has returned and a successful response start has been emitted; the final response body is not delivered by the synthetic ASGI harness. The first request therefore has an unknown outcome from the caller's point of view while engine state and its success diagnostic are authoritative. Compare exact records, snapshot/cursor identities, last-success, run order and run IDs before and after the retry.

This is not exactly-once delivery and does not add request deduplication. A future idempotency key would require a separately approved contract for tenant scope, key/content binding, persistence and retention; this synthetic stage does not add any of those. No arbitrary failure after engine commit, 1C behavior, persistence, API contract change, or client-side retry policy is inferred.


### Observed synthetic API result

At code/test SHA `46540c161797520210b4e26f595e2677b8fe4c90`, API Actions [run 42463671441: PASS](https://github.com/Simplkz/SIM/actions/runs/42463671441) passed **224/224 tests** in 26.038 s; the push-triggered run [42463666661](https://github.com/Simplkz/SIM/actions/runs/42463666661) also passed. Two API tests inject a `ConnectionError` in the ASGI send callable after the route returns HTTP 200 but before a response body is accepted. The engine's successful run diagnostic and committed state remain visible after the simulated response loss. Retrying full for the same fixture leaves all six records and advanced delta cursor 002 unchanged, then appends a new success run. Retrying delta begins at cursor 002, inserts zero records on the fixture's empty terminal page, keeps cursor 002, and appends a separate success run. No runtime change was needed. Web was not triggered for this API/test/contract-only commit; final documentation-head runs are linked from draft PR #44.

## Non-goals

Synthetic in-memory tests only. No 1C connection, source-object assumptions, real data, runtime adapter, persistence/schema/migrations, new API, roles, permissions, CP-007 write access, or deployment. Full G0 remains **NOT PASSED**.