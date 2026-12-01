# Code reading — Apache Fineract® at the pinned commit

**Commit:** `apache/fineract` `develop` @ `a7ba25277839265ffba896562533a0789daa4db6` (committed 30 Nov 2026)
**Purpose:** record the source facts behind the predictions in `PROTOCOL.md` §6. This document describes code as read; runtime behaviour is what the study measures.

Paths are relative to the Fineract repository root. Line numbers refer to the pinned commit.

## 1. Which pipeline serves the money-moving endpoints

At the pinned commit, 31 API resources dispatch through the new `CommandDispatcher` (module `fineract-command`). The money-moving resources still call the legacy `PortfolioCommandSourceWritePlatformService`:

| Endpoint group | Resource |
| --- | --- |
| Loan transactions | `fineract-provider/.../portfolio/loanaccount/api/LoanTransactionsApiResource.java` |
| Savings transactions | `fineract-savings/.../portfolio/savings/api/SavingsAccountTransactionsApiResource.java` |
| Account transfers | `fineract-account-transfer/.../portfolio/account/api/AccountTransfersApiResource.java` |
| Working-capital loan transactions | `fineract-working-capital-loan/.../workingcapitalloan/api/WorkingCapitalLoanTransactionsApiResource.java` |

**Consequence:** the FINERACT-2485 idempotency hooks do not apply to these endpoints at this commit. H1–H8 target the legacy pipeline.

## 2. Legacy pipeline — how a key is checked

File: `fineract-core/src/main/java/org/apache/fineract/commands/service/SynchronousCommandProcessingService.java`

1. **Lookup first** (line 134, `exceptionWhenTheRequestAlreadyProcessed`, lines 258–280): finds an existing command by action name, entity name and key, then branches on its status:
   - `UNDER_PROCESSING` → `IdempotentCommandProcessUnderProcessingException`, mapped to HTTP 425 in `fineract-core/.../infrastructure/core/exceptionmapper/IdempotentCommandExceptionMapper.java` line 57
   - `PROCESSED` → `IdempotentCommandProcessSucceedException`, which replays the stored result (basis for H2)
   - `ERROR` → `IdempotentCommandProcessFailedException`, unless the call is an internal retry
2. **Then insert** (lines 138–141): outside a batch, `CommandSourceService.saveInitial(...)` writes the command row immediately; inside a batch with an enclosing transaction, `getInitialCommandSource(...)` builds it without saving.

File: `fineract-core/src/main/java/org/apache/fineract/commands/service/CommandSourceService.java`

- `saveInitial` calls `saveAndFlush` (line 80). A `JpaSystemException` caused by a key conflict is mapped to `IdempotentCommandProcessUnderProcessingException` (lines 81–83, check at line 138).
- `findCommandSource` (lines 165–167) looks up by `actionName`, `entityName` and `idempotencyKey` only. **The payload is not compared** (basis for H4).

## 3. Legacy pipeline — the database constraint

File: `fineract-provider/src/main/resources/db/changelog/tenant/parts/0061_add_idempotency_key_to_command_source.xml`, line 39:

`UNIQUE_PORTFOLIO_COMMAND_SOURCE` on `m_portfolio_command_source (action_name, entity_name, idempotency_key)`.

**Consequence:** two concurrent requests with the same key can both pass the lookup, but only one insert succeeds; the other gets the conflict mapped to "under processing" (basis for H1). FINERACT-2096 asks for exactly this response on a race, so the ticket may already be resolved; H1 tests it.

Inside a batch with an enclosing transaction, the row is inserted at commit, so the constraint fires then and the whole batch rolls back (basis for H7). The error code the client receives is not determined from the code alone.

## 4. Requests without a key

File: `fineract-core/src/main/java/org/apache/fineract/commands/service/IdempotencyKeyResolver.java`

The key is taken from the request; if absent, from a request attribute; if absent, **generated** by `IdempotencyKeyGenerator::create`. A retry without a key therefore gets a new key and is treated as a new operation (basis for H3, the positive control).

`fineract-provider/src/main/resources/application.properties`:

- line 221: header name `Idempotency-Key`
- line 222: `fineract.idempotency-key-validation-enabled` defaults to `false` (the missing-key warning added by FINERACT-2738 is off by default)

## 5. Purge of processed commands

File: `fineract-provider/src/main/resources/db/changelog/tenant/parts/0075_add_processed_commands_purge_job.xml`

- Setting `purge-processed-commands-older-than-days`: value `30`, `enabled = false` (lines 33–37)
- Job "Purge Processed Commands", cron `0 0 1 * * ?`, `is_active = false`

**Consequence:** by default nothing is purged. If an operator enables the job, processed command rows older than the setting are deleted, and a later retry with the same key would find no record (basis for H5, which runs with the job enabled).

## 6. New pipeline (FINERACT-2485), for comparison

File: `fineract-command-idempotency/src/main/java/org/apache/fineract/command/idempotency/hook/IdempotencyCheckCommandHook.java`

- Lines 81–83: the key is **claimed** with an insert under a unique constraint. The code comment states that a read-only check followed by execution "lets every racer through".
- Line 107: `matchesStoredRequest` compares the payload; a mismatch throws `CommandIdempotencyConflictException` (409).
- `IdempotencyCommandProperties.java` line 78 and `application.properties` line 1278: `claim-timeout` defaults to 10 minutes; an abandoned claim is reported, not left waiting forever.

These are the behaviours the legacy pipeline lacks for H4 and H6. They apply to the money-moving endpoints only once those endpoints migrate to `CommandDispatcher`.

## 7. Open points to confirm at runtime or with maintainers

- H6: whether a client can ever get a definitive answer on the legacy pipeline after a crash, given there is no claim timeout.
- H7: the HTTP status returned to the losing batch.
- H4, H5, H6: whether the behaviour is intended. Asked on the dev list before publication.
