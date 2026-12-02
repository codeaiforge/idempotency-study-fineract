# Payment-Services Scorecard — before measurement

**System:** Apache Fineract® money-moving endpoints (loan repayment, savings deposit, account transfer)
**Commit:** `a7ba25277839265ffba896562533a0789daa4db6`
**Basis:** documentation and code reading only (`docs/code-reading.md`); no runtime measurements
**Scorecard:** CodeAIForge Payment-Services Scorecard v1.0; questions as published, not reworded. Yes = 2 · Partly = 1 · No = 0.
**Scored by:** Claude Code from code reading (AI-assisted), 2026-12-01; scoring rule and the resulting scores decided by Dimitris Sofianos, 2026-12-02. Facts are cited by file and line and open to review on `dev@fineract.apache.org`.
**Scoring rule:** Yes (2) only when the code does all of it, by default, with no caveat; Partly (1) when it does some of it; No (0) otherwise. In doubt, the lower score.

Paths are relative to the Fineract repository root, lines at the pinned commit. The scorecard asks what is true in production; here it is read as what the code at the pinned commit does by default, for the three study endpoints. Several questions concern deployment (alerting, rate limiting at a gateway) that an operator may add around Fineract; those are scored on what Fineract itself ships. "None found" means a search of the source found nothing, not proof of absence.

## Money correctness

| # | Question | Score | Evidence (file:line or doc link) |
| --- | --- | --- | --- |
| 1 | **Idempotency key** — Every create endpoint requires an idempotency key, stored with a request hash in the same transaction. | 1 | Key stored under a unique constraint and the stored result replayed: `fineract-provider/src/main/resources/db/changelog/tenant/parts/0061_add_idempotency_key_to_command_source.xml:39`, `fineract-core/.../commands/service/SynchronousCommandProcessingService.java:258-280`. Not required: generated when absent (`fineract-core/.../commands/service/IdempotencyKeyResolver.java:36`), missing-key validation off by default (`fineract-provider/src/main/resources/application.properties:222`). No request hash: lookup by action, entity and key only (`fineract-core/.../commands/service/CommandSourceService.java:165-167`). Whether the command row shares the business transaction is not settled from the code (`CommandSourceService.java:80`). |
| 2 | **Questions vs instructions** — Reads and checks may retry; calls that move money are never retried automatically. | 0 | The whole command, money-moving ones included, is re-executed automatically up to 3 times on optimistic-lock and concurrency failures and on "under processing": `application.properties:588-592`, `SynchronousCommandProcessingService.java:90-93`. Each retry follows a rollback, so it re-runs a command that did not commit; it is still an automatic retry of an instruction. Scoring rule: an instruction is retried automatically, so No. |
| 3 | **Unknown is a state** — A timeout or 5xx leaves the payment unknown (still processing), never marked failed. | 1 | The three endpoints make no downstream call. A command interrupted between claim and outcome stays `UNDER_PROCESSING` and is answered 425, not marked failed: `SynchronousCommandProcessingService.java:264-270`, `fineract-core/.../infrastructure/core/exceptionmapper/IdempotentCommandExceptionMapper.java:57`. Nothing moves it out of that state (see 4; H6). |
| 4 | **Reconciliation loop** — A scheduled job settles unknown payments by asking the downstream system with your key. | 0 | None found: no job or timeout settles a command left `UNDER_PROCESSING` on the legacy pipeline (`docs/code-reading.md` §6–§7; the new pipeline's `claim-timeout` does not apply to these endpoints). |
| 5 | **State machine guards** — Allowed transitions are enforced in the domain and saved with compare-and-set. | 1 | Loan transitions in `fineract-loan/.../portfolio/loanaccount/domain/DefaultLoanLifecycleStateMachine.java:36`; optimistic locking on `Loan` (`fineract-loan/.../loanaccount/domain/Loan.java:114`) and `SavingsAccount` (`fineract-savings/.../portfolio/savings/domain/SavingsAccount.java:139`), retried on conflict (2). Scoring rule: an explicit state machine is shown for loans only; savings and transfer transitions are not shown to be guarded the same way, so Partly. |
| 6 | **Short transactions** — No remote call ever runs inside a database transaction. | 1 | No remote call found in the three endpoints' command path. Webhooks are sent asynchronously (`fineract-provider/.../infrastructure/hooks/processor/WebHookProcessor.java:78`, `enqueue`); external events go through an outbox (7). To confirm at runtime. Scoring rule: shown absent by code reading only, not yet by measurement, so Partly. |

**Group:** 4 / 12

## Messaging

| # | Question | Score | Evidence (file:line or doc link) |
| --- | --- | --- | --- |
| 7 | **Transactional outbox** — Events are written to an outbox in the same transaction as the change they describe. | 1 | `fineract-core/.../infrastructure/event/external/service/ExternalEventService.java:47` (`@Transactional`), `:73` (saved to `m_external_event`), sent later by a job. Scoring rule: external events are off by default (`application.properties:182`, `FINERACT_EXTERNAL_EVENTS_ENABLED:false`), so Partly. |
| 8 | **Idempotent consumer** — Consumers store processed event IDs in the same transaction as their effect. | 0 | None found. Fineract consumes no business events; its only Kafka listener carries Spring Batch partitions (`fineract-provider/.../infrastructure/springbatch/messagehandler/kafka/KafkaRemoteMessageListener.java`). |
| 9 | **Async command, 202** — Long work is accepted with 202 only after the broker's ack, with retry and dead-letter topics. | 0 | The three endpoints are synchronous. 202 appears only in COB and loan-lock APIs (`fineract-provider/.../cob/api/InternalLoanAccountLockApiResource.java:90`, `COBCatchUpExecutorHelper.java:40`). |
| 10 | **Schema contract** — Event schemas live in a registry with enforced compatibility, and CI tests new versions. | 1 | Avro schemas versioned in the repository (`fineract-avro-schemas/`); no registry or compatibility check found in its build. |

**Group:** 2 / 8

## Resilience at the edges

| # | Question | Score | Evidence (file:line or doc link) |
| --- | --- | --- | --- |
| 11 | **Deadlines & breakers** — Every remote call has connect and read deadlines, and each dependency has a circuit breaker. | 1 | Shared HTTP client deadlines, 30 s by default: `application.properties:284-285`, applied in `fineract-provider/.../infrastructure/core/config/OkHttp3Config.java:46`. The webhook client sets none of its own (`fineract-provider/.../infrastructure/hooks/processor/ProcessorHelper.java:79-85`). No circuit breaker found. |
| 12 | **Guarded webhooks** — Webhooks are signed, refuse private addresses and redirects, and retry from a queue. | 0 | None found in `ProcessorHelper.java` or `WebHookProcessor.java`: no signature, no address or redirect check; a failure is logged, not retried (`ProcessorHelper.java:111`). |
| 13 | **Shared rate limits** — Per-customer rate limits are shared by all replicas, answering 429 with Retry-After. | 0 | None found; only a disabled health indicator for rate limiters (`application.properties:448`). |

**Group:** 1 / 6

## Operations

| # | Question | Score | Evidence (file:line or doc link) |
| --- | --- | --- | --- |
| 14 | **Singleton scheduled jobs** — Jobs that must run once use a database lock timed by the database clock. | 1 | A "currently running" flag on the job row guards re-entry (`fineract-provider/.../infrastructure/jobs/service/JobRegisterServiceImpl.java:213-217`, `SchedulerWritePlatformServiceJpaRepositoryImpl.java:179`); no lock timed by the database clock found. |
| 15 | **Probes & shutdown** — Liveness checks only the process; shutdown drains in-flight work before exit. | 2 | Liveness and readiness probes on (`application.properties:444-446`); graceful shutdown with a 30 s phase timeout (`application.properties:510-511`). |
| 16 | **Burn-rate alerts** — Alerts fire on SLO error-budget burn rate, and every alert has a runbook. | 0 | None shipped; only a Prometheus endpoint is exposed (`application.properties:456`). |

**Group:** 3 / 6

**Total:** 10 / 32
