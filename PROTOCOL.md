# Experiment Protocol — Exactly-Once Execution of Money-Moving APIs in Apache Fineract

**Repository:** `codeaiforge/idempotency-study-fineract`
**Author:** Dimitris Sofianos, CodeAIForge
**Protocol version:** 1.12
**Registered:** tag `prereg-v1` — this file must not change after that tag except through a dated entry in [§12 Amendments](#12-amendments).

---

## 1. Research question

> Under network and process failures, does Apache Fineract execute each money-moving API request exactly once on the legacy command pipeline that serves those endpoints at the pinned commit?

## 2. Motivation

Clients of payment systems retry when a call times out. If the server already committed the first attempt, a non-idempotent retry posts the operation twice (double repayment, double transfer).

Fineract added a new idempotency layer in FINERACT-2485 (merged 24–30 Nov 2026). At commit `a7ba252` the money-moving endpoints — loan transactions, savings transactions, account transfers — still use the legacy pipeline. Their behaviour under failure has not been measured with fault injection.

This study measures it and publishes the result, including null results.

## 3. System under test

| Item | Value |
| --- | --- |
| Fineract source | `apache/fineract`, branch `develop`, commit `a7ba25277839265ffba896562533a0789daa4db6` |
| Fineract image | built from that commit; image digest recorded in `env/versions.lock` |
| Databases | PostgreSQL 16.x; MariaDB 11.8, the 11.x long-term release, pinned by digest, with the server settings of Fineract's own MariaDB setup at the pinned commit (`config/docker/mariadb/conf.d/mariadb_compat.cnf:17`, `config/docker/mysql/conf.d/server_collation.cnf:26,28`): `innodb_snapshot_isolation=OFF`, `character-set-server=utf8mb4`, `collation-server=utf8mb4_unicode_ci`; plus `skip-name-resolve`, so a client's host is its address on the target's network, which the kill (§11) matches to a replica (kit ADR-0022). These settings are part of what is measured: from MariaDB 11.6, `innodb_snapshot_isolation` is on by default, so a transaction that reads a row another has changed since its snapshot fails instead of reading the newer version, which changes how concurrent writes conflict. Exact digests in `env/versions.lock` |
| Replicas | 1 and 3, behind an HAProxy round-robin load balancer at both levels, so the network path is the same (kit ADR-0017) |
| Fault injection | Toxiproxy for the lost response (H2, H3); SIGKILL of the target's container (a Fineract replica, or the reference service), then a restart, for the kill (H6, R6; kit ADR-0018, ADR-0019). Toxiproxy's digest in `env/versions.lock` |
| Client | the kit's HTTP client (JDK `java.net.http`), one request per attempt (kit ADR-0006) |
| Endpoints | `POST /loans/{id}/transactions?command=repayment`, `POST /savingsaccounts/{id}/transactions?command=deposit`, `POST /accounttransfers` |
| Harness | Payment Correctness Kit (`codeaiforge/payment-correctness-kit`), version pinned in `env/versions.lock`; Fineract is reached through the kit's `fineract` target adapter |
| Reference system | `codeaiforge/java-payment-service`, commit pinned in `env/versions.lock`, via the kit's `reference` target adapter |

**Why a reference system.** `java-payment-service` is designed for exactly-once handling (idempotency keys with payload check, unknown-outcome handling, transactional outbox). Running the same cells against it shows what the expected "correct" outcome looks like under identical faults. It is a comparison, not a competitor: the study does not rank the two systems.

## 4. Definitions

- **Intent** — one business operation the client means to perform once. Each intent has a client-generated `intent_id` (a version-4 UUID derived from the trial's seed, so the seed reproduces it) recorded in the client log *before* the first attempt. Every attempt carries it as `receiptNumber`, with `paymentTypeId` 1, which Fineract stores in `m_payment_detail` (non-unique indexes only; kit ADR-0012). `externalId` is not used: its unique indexes on the transaction tables would turn a duplicate into a rejected insert and hide it, and the transfer endpoint does not store it.
- **Attempt** — one HTTP request sent for an intent. An intent has ≥ 1 attempts.
- **Execution** — a ledger row created for an intent, not reversed, whose payment detail carries the intent's `receipt_number`: a repayment in `m_loan_transaction`, a deposit in `m_savings_account_transaction`, or a transfer in `m_account_transfer_transaction` (one per transfer; its withdrawal and deposit rows are not counted again).
- **Duplicate** — an intent with more than one execution.
- **Missed execution** — an intent the client was told succeeded, with zero executions.
- **Ledger drift** — Σ over the trial's accounts of |actual balance change − expected balance change|, in currency units, where the expected change is one execution of the intent, computed from the client intent log alone. A duplicate or a missed transfer of 1.00 is a drift of 2.00 (one account too much, the other too little).
- **Definitive answer** — the client receives, within T = 60 s of the first attempt, a response from which it can tell whether the intent succeeded or failed: a 2xx (first answer or replay), or a 4xx other than 408, 425 and 429, which ask the client to try again. A timeout, a failed connection and a 5xx leave the outcome unknown. This describes what the client knows, never what the ledger holds; the kit's retries stop at the first definitive answer (§5).

## 5. Variables

**Independent (varied):**

| Variable | Levels |
| --- | --- |
| System | Fineract · reference system (H1–H4 and H6 only) |
| Fault | none · response lost after commit · process killed after the command is claimed, before its outcome commits |
| Key policy | same key on retry · no key · same key, different payload |
| Concurrency | 1 · 50 parallel attempts per intent (H1) · 2 concurrent batches per intent (H7) |
| Database | PostgreSQL · MariaDB |
| Replicas | 1 · 3 |
| Endpoint | loan repayment · savings deposit · account transfer (one per Fineract cell; kit ADR-0013) |

**Dependent (measured):** duplicates, missed executions, ledger drift, HTTP status distribution of attempts, time to definitive answer.

**Controlled (held constant):** Fineract commit and image digest, database versions, account setup (one fresh account per trial, created through Fineract's API when the target starts, before the controls; setup calls are not attempts and appear in no result; kit ADR-0014), JVM flags, client timeout (5 s), retry policy (max 5 attempts, exponential backoff 100 ms base, full jitter), host machine (spec recorded in `env/host.txt`), random seeds, command pipeline (legacy: the only one serving the three endpoints at the pinned commit, `docs/code-reading.md` §1).

## 6. Hypotheses

Expected outcomes are derived from reading the source at the pinned commit (see `docs/code-reading.md`). Each hypothesis states what would refute it.

| ID | Kit scenario | Condition | Prediction | Refuted if |
| --- | --- | --- | --- | --- |
| H1 | F1-S1 | Same key, 50 concurrent attempts, no fault | Exactly 1 execution per intent; other attempts get 425 | Any intent has ≥ 2 executions |
| H2 | F1-S2 | Same key, response dropped after commit, retry | 0 duplicates; retry gets the stored success replayed | Any duplicate, or retry lacks a definitive answer |
| H3 | F1-S3 | No key, response dropped after commit, retry | Duplicates occur (no protection by design) | 0 duplicates in all trials (would also invalidate the harness — see §7) |
| H4 | F1-S4 | Same key reused with a different payload (legacy) | Stored result of the first request is replayed; second payload not executed; no rejection | Request is rejected with 409/422, or second payload executes |
| H5 | F1-S5 | Same key retried after "Purge Processed Commands" removed the record | Request executes again | Request is replayed or rejected |
| H6 | F1-S6 | JVM killed after the command row is written, before outcome is recorded | 0 executions (transaction rolled back); retries get 425 until the end of the run | Any execution, or a definitive answer is returned |
| H7 | F1-S7 | Batch API, `enclosingTransaction=true`, same key in 2 concurrent batches | Exactly 1 execution. The losing batch may be replayed (`200-replayed`) or rolled back; the code does not settle which (`docs/code-reading.md` §7), and the statuses recorded for its request tell which path was taken | ≥ 2 executions |
| H8 | F1-S8 | Error code listed in `idempotency-recoverable-error-codes`, then retry with same key | Key is released; retry executes exactly once | 0 or ≥ 2 executions after the retry |

**Reference-system predictions (R):** R1 = H1 holds; R2 = H2 holds; R3 = duplicates occur without a key (its API requires a key, so the no-key run sends a fresh key on every attempt, as a client that does not reuse its key would; kit ADR-0003); R4 = same key with a different payload is rejected (409/422) with 0 extra executions; R6 = the killed attempt leaves 0 executions, and after the restart the same-key retry gets a definitive answer with no duplicate and no missed execution (the kit's F1-S6 event). A refuted R-prediction is reported as a defect in the reference system and fixed in public.

H5 requires enabling the "Purge Processed Commands" job and its `purge-processed-commands-older-than-days` setting; both ship disabled at the pinned commit (changelog `0075`). H4, H5 and H6 describe behaviour that may be intended. They are measured and reported as behaviour, not labelled defects, until Fineract maintainers have commented (§10).

How the kit drives H5, H6 and H8, so that each condition comes from Fineract's own behaviour:

- **H5:** the kit sets `purge-processed-commands-older-than-days` to 0 through Fineract's configuration API, runs the job on demand, and waits until the intent's command row is gone. No clock is moved and the kit writes nothing to the database (kit ADR-0020).
- **H6:** see §11 for the kill window.
- **H8:** the recoverable error is raised through Fineract's own API while the command is processed, after its key is stored. Fineract frees the key of a failed command only when every error code of the failure is listed in the `idempotency-recoverable-error-codes` setting (`fineract-core/src/main/java/org/apache/fineract/commands/service/RecoverableErrorClassifier.java:41-60`); the setting ships with two client and group activation codes, which no payment raises. The kit appends one code per endpoint to the setting, once per target:
  - savings deposit and transfer: `error.msg.saving.account.blocked.transaction.not.allowed`, raised while the account (a transfer's source) is blocked; the account is then unblocked;
  - loan repayment: `error.msg.loan.must.be.active.fully.paid.or.overpaid`, raised while the loan's disbursement is undone; the disbursement is then made again on the same date and amount.

  H8's prediction holds only with these codes listed. Without them Fineract keeps the key and replays the failure on the retry, with 0 executions. A trial whose first attempt executed stops the run (kit ADR-0023).

## 7. Controls

| Control | Purpose | Pass criterion |
| --- | --- | --- |
| **Positive control** = H3 (kit `F1-S3`) | Proves the harness can detect a duplicate | ≥ 1 duplicate observed. If not, **all** zero-duplicate results are void. |
| **Negative control** (kit `C0`) | Proves the harness does not invent duplicates or drift | Fault = none, key = same, concurrency = 1: 0 duplicates, 0 drift |
| **Seeded defect** | Tests the test | Run H2 against a Fineract build with the idempotency check removed (`patches/break-idempotency.patch`); the kit must report ≥ 1 duplicate. Run on every Fineract cell, n = 1,000, as a cell of its own (`--seeded-defect`, cell id suffixed `-seeded-defect`; kit ADR-0024), controls first |

Controls run first. If any control fails, the experiment stops and the harness is fixed under a §12 amendment.

**Stopped runs.** The kit stops a run when a trial did not test its scenario: a commit that was never observed, or, under H8, a first attempt that executed. A stopped run is reported with the rows it wrote, and its cell is run again in full under a §12 amendment, with the stopped run kept in `results/`. A run is never resumed from the trial where it stopped, and no cell is re-run to change a verdict.

## 8. Sample size and statistics

- Each trial = one intent with its retries, on a fresh account balance.
- A Fineract cell is database × replicas × endpoint: 2 × 2 × 3 = 12 cells, named `fineract-<db>-r<replicas>-<endpoint>`. The reference system runs one cell, `reference-postgres-r1`. The seeded-defect control (§7) adds one cell per Fineract cell. The n below applies to every cell, so each endpoint is measured at the full n.
- For a hypothesis predicting **zero** events, n = 3,000 trials per cell. If 0 events are observed, the one-sided 95% upper bound on the event rate is ≈ 3/n = **0.1%** (rule of three).
- Exception, H6 and R6: n = 300 trials per cell, giving an upper bound of ≈ 1% if 0 events are observed. Every H6 trial kills a replica and waits for it to serve again: about 88 s per trial in the kit's own CI at `v0.2.0` (n = 1, PostgreSQL, 1 replica, savings deposit; no study data). At n = 3,000 that is about 73 hours per cell and 37 days for the 12 Fineract cells on the study host. H6 predicts behaviour (§6), not the absence of a defect, and n = 300 is enough to state it. H6 runs on every Fineract cell, so the 3-replica cells, where a restarted replica and a surviving one meet, are measured too. This n was set before any study run, for this reason only.
- For H5, which predicts events, n = 1,000; report the rate with a Wilson 95% confidence interval.
- H3 (the positive control, `F1-S3`) and the negative control `C0` have no run of their own: `pck run` runs both first, each at the run's n (§9). H3 is reported per run, from those controls, with a Wilson 95% confidence interval; every run gives at least 300 trials.
- No significance testing between cells is planned; results are reported per cell.
- Each hypothesis is decided by its own "Refuted if" column in §6, applied to the per-trial rows of each cell. The kit's verdict (Holds when the scenario's event occurs in no trial, Refuted otherwise) is reported next to it, but it is not the hypothesis verdict. The two read in opposite directions where the prediction expects the event: for H5 (a second execution) and H6 (no definitive answer), the kit's Refuted is the outcome predicted. H4's "no rejection" is read from the `statuses` column.
- Seeds: first 8 bytes (big-endian signed `long`) of SHA-256 over the UTF-8 string `"<scenario_id>|<cell_id>|<run_index>"`, as implemented by the kit; listed in each result row.

## 9. Procedure

0. Score Fineract's money endpoints with the CodeAIForge Payment-Services Scorecard (16 questions) from documentation and code reading only. Commit the scores to `scorecard/before.md` before the `prereg-v1` tag.
1. Pin the environment: kit tag, Fineract commit and image digests in `env/versions.lock`.
2. Start the cell: the kit starts Fineract and its database from the digests in `env/versions.lock` and creates one fresh account per trial through Fineract's API.
3. Run each hypothesis on the cell: `pck run <F1-Sn> --target fineract --db <db> --replicas <r> --endpoint <endpoint> --n <n>`. Each `pck run` runs the controls (`C0`, `F1-S3`) first, at the same n, and runs no scenario if one fails (exit 3): the experiment then stops (§7).
4. Every cell runs every hypothesis this way, with n from §8. The cells and their exact commands are listed in `cells/README.md`. Timeout and retry policy are not flags, so no cell can change them (kit ADR-0016).
5. After each trial the kit's **oracle** queries the Fineract database on a separate read-only connection, never through the Fineract API, and compares ledger rows with the client intent log. The queries used are versioned in the kit's `fineract` adapter at the pinned tag. For H6 and R6 only, the kit also holds a lock on a second, write-capable connection (§11); that connection writes no rows and decides no verdict.
6. Raw results go to `results/<F1-Sn>/<cell>/<run>.csv`, one row per trial: `intent_id, attempts, statuses, executions, drift, time_to_answer_ms, seed`.
7. `pck report results/` produces `results/summary.md`: per cell, run and scenario, n, events, rate, 95% interval and the kit's verdict. At the pinned kit version it does not render the HTTP status distribution; that is counted from the `statuses` column of the raw files. No manual edits to result files.
8. Re-score with the scorecard using the measured results (`scorecard/after.md`). Report every score that changed and the evidence that changed it.

**Change control.** The repository runs `codeaiforge/git-native-sdlc-controls` in CI (`.github/workflows/controls.yml`) on every push to `main` and every pull request. Every change gets a risk tier and an evidence record from the paths it touches (`.github/sdlc-controls/components.yaml`), and AI-assisted changes carry `AI-Assisted` and `AI-Tool` trailers in git. Changes touching `PROTOCOL.md`, `env/`, `cells/` or `results/` are the highest tier. The study has one maintainer and changes land on `main` directly, so no independent approver is recorded in git: the evidence record marks the approver controls as required and not verified, rather than met. Independent review of the method comes from the dev-list review before `prereg-v1` (§10). With the `prereg-v1` tag and the `integrity` check (protocol freeze, add-only results), this makes the claim "no change to hypotheses, oracle or analysis after `prereg-v1` without a §12 amendment" checkable from the git history alone.

## 10. Review and disclosure

1. Before publication, post the method and per-hypothesis results to `dev@fineract.apache.org` and request maintainer comment, especially on H4, H5, H6.
2. Wait at least 14 days for replies. Quote replies (with permission) in the report.
3. File JIRA issues only for behaviour that maintainers confirm is unintended.
4. If H1 holds, post the evidence on FINERACT-2096 and suggest closing it.
5. Offer the kit's F1 scenarios (or a subset) to Fineract as end-to-end tests.

Nothing here is a security vulnerability disclosure. If any finding could let an attacker move funds, it goes privately to `security@apache.org` first and is withheld from publication until resolved.

## 11. Threats to validity

- **Internal** — Toxiproxy timing may not match production failure timing; container scheduling adds noise. Mitigation: every fault fires on a database signal, never on a wall-clock delay or a log line. The kit polls Fineract's database on the oracle's read-only connection: a lost response is held back until the intent's ledger row (§4) is visible there, so it is committed. For the kill, the kit holds `SELECT … FOR UPDATE` on the trial's account row (the loan, or the savings account: a transfer's source) on a second connection of its own, separate from the oracle's, which reads and locks but writes no rows (§9 step 5), so Fineract's business transaction blocks and cannot commit. Once an `m_portfolio_command_source` row with status 4 (under processing) whose stored request carries the intent id is visible, the replica whose session waits on that lock is killed with SIGKILL and started again, then the lock is released and the dead transaction rolls back (kit ADR-0002, ADR-0015, ADR-0018). The lock decides only when the kill happens, never whether it hits a claimed, uncommitted command. On the reference system the window is a share lock on its payment table (kit ADR-0019). Runs are repeated on two databases.
- **External** — Three endpoints, one commit, one host, synthetic load. Only the legacy command pipeline is measured; the new pipeline (FINERACT-2485) serves none of the three endpoints at the pinned commit. Results do not generalise to other endpoints, versions or deployments with different proxies or gateways.
- **Construct** — "Duplicate" counts ledger rows only. Side effects such as external events, webhooks or notifications sent twice are not measured (future work).
- **Researcher bias** — Hypotheses and pass criteria are fixed by the `prereg-v1` tag; all cells are reported, including nulls; deviations are logged in §12.

## 12. Amendments

| Date | Section | Change | Reason |
| --- | --- | --- | --- |
| — | — | — | — |
| 2026-12-13 | §5 (host machine), `env/host.txt` | Runs use the recorded machine with kernel 6.8.0-155-generic, not 6.8.0-151-generic as recorded on 2026-12-02; the kernel reports MemTotal 131,749,124 kB, 8 kB more than recorded, from the same 128 GB. CPU, disk, OS release, Docker 29.1.3, OpenJDK 21.0.13.1 and the CPU governor are as recorded. No hypothesis, threshold, n or cell changed | A kernel patch update was installed on the host between the recording and the first run; found by checking the host against `env/host.txt` before the first run, recorded before any run |

## 13. Outputs

- `results/summary.md` — table per hypothesis: n, events, rate, 95% interval, status distribution (from the raw files' `statuses` column, §9 step 7), verdict (holds / refuted), with the reference-system result beside each Fineract result where run
- `scorecard/before.md` and `scorecard/after.md` — scorecard results with evidence links
- Figures and carousel built with the CodeAIForge Information Design System
- A `java-payment-service` tutorial episode: testing unknown outcomes with the kit
- Case study page on codeaiforge.com: question → method → controls → results → threats to validity → upstream outcome → reproduction link
- Upstream links: dev-list thread, JIRA comments, PR (if any)

## 14. Licence

Study code (adapters, scenarios, oracle, analysis): Apache License 2.0. Results and text: CC BY 4.0. The kit is licensed separately under Apache 2.0 in `codeaiforge/payment-correctness-kit`.

## Change log

Versions before 1.8: see the git history of this file.

| Version | Section | Change | Reason |
| --- | --- | --- | --- |
| 1.8 | §3 | MariaDB server settings named in full, with Fineract's files they come from and why they matter | Kit ADR-0022: the settings change how concurrent writes conflict, so they belong to what is measured |
| 1.9 | §6 (H8) | The setting `idempotency-recoverable-error-codes` and the two codes the kit appends are listed per endpoint; H8 is stated to hold only with them listed | Kit ADR-0023: without the codes Fineract keeps the key and replays the failure |
| 1.10 | §6 (H7) | Wording only: the prediction no longer says the losing batch is rolled back; the recorded statuses tell whether it was replayed or rolled back. The prediction (exactly 1 execution) and "Refuted if" are unchanged | Kit ADR-0021: in kit development (n = 5, not a study result) the losing batch was replayed, so the text must not claim the rollback path |
| 1.11 | §3, §5, §6 (R6), §9, §11, §13 | Wording checked against the kit's `docs/PRODUCT.md` and `README.md`: fault injection names the kill as well as Toxiproxy; the fault levels drop "response delayed beyond client timeout", which no hypothesis uses and the pinned kit does not implement; the kill is described as after the claim, before the outcome; concurrency names H7's 2 batches; R6 states the killed attempt leaves 0 executions and the retry is judged by the F1-S6 event; §9 step 5 names R6's lock too; §9 step 7 and §13 say the status distribution comes from the raw files; §11 names the kill's second connection instead of referring to one not yet introduced | The protocol described a fault level no cell runs, a summary column the pinned kit does not produce, and an R6 text whose "0 executions" read as the intent's total, which the kit counts as a missed execution when the retry succeeds (kit ADR-0019 noted this in development, n = 2, not a study result). No hypothesis, threshold or n changed |
| 1.12 | §4 | Definitive answer and ledger drift defined as the pinned kit computes them: a definitive answer is a 2xx or a 4xx other than 408, 425 and 429; drift compares each account's balance change with one execution of the intent | The protocol's definitions differed from what kit `v0.2.0` writes to the `time_to_answer_ms` and `drift` columns (`AttemptOutcome.definitive()`; `docs/PRODUCT.md` §7). No hypothesis, threshold or n changed |
