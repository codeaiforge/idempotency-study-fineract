# Exactly-Once Execution of Money-Moving APIs in Apache Fineract®

**An independent, pre-registered study by [CodeAIForge](https://www.codeaiforge.com/).**

When a payment call times out, can the client safely retry? This study tests Apache Fineract's loan repayment, savings deposit and account transfer APIs under lost responses, concurrent retries and process crashes. It measures, from the database ledger, whether each business operation is executed exactly once.

[![Code: Apache 2.0](https://img.shields.io/badge/code-Apache_2.0-blue.svg)](LICENSE)
[![Results and text: CC BY 4.0](https://img.shields.io/badge/results-CC_BY_4.0-lightgrey.svg)](LICENSE-CC-BY-4.0.txt)
![Status: protocol in review](https://img.shields.io/badge/status-protocol_in_review-orange.svg)

> **Independent study.** Not affiliated with or endorsed by the Apache Software Foundation or the Apache Fineract project.

---

## Status

| Stage | State |
| --- | --- |
| Protocol drafted | Done: [`PROTOCOL.md`](PROTOCOL.md) |
| Community review of the method | In progress on `dev@fineract.apache.org` |
| Pre-registration (`prereg-v1` tag) | Pending: after the test kit reaches `v0.2.0` |
| Test runs | Not started |
| Results and maintainer review | Not started |
| Publication | Not started |

**No experimental runs happen before the `prereg-v1` tag.** The tag fixes the hypotheses, predictions, sample sizes and pass criteria before any data exists. Later changes are allowed only as dated amendments in [`PROTOCOL.md` §12](PROTOCOL.md#12-amendments).

## Research question

> Under network and process failures, does Apache Fineract execute each money-moving API request exactly once on the legacy command pipeline that serves those endpoints at the pinned commit?

## Why this matters

Clients retry payment calls when they time out. If the server already committed the first attempt and the retry is not recognised, the operation is posted twice. Fineract added a new idempotency layer in November 2026 (FINERACT-2485). At the pinned commit, the money-moving endpoints still run on the legacy command pipeline, whose behaviour under failure has not been measured with fault injection. See [`docs/code-reading.md`](docs/code-reading.md) for the source analysis behind the predictions.

## Hypotheses at a glance

| ID | Scenario | Prediction (from the code) |
| --- | --- | --- |
| H1 | Same key, 50 concurrent attempts | Exactly one execution |
| H2 | Same key, response lost after commit, retry | No duplicate; stored result replayed |
| H3 | No key, response lost after commit, retry | Duplicates (positive control) |
| H4 | Same key, different payload | Old result replayed, not rejected |
| H5 | Same key after the purge job removed it | Executes again |
| H6 | Crash between claim and outcome | No execution; no definitive answer |
| H7 | Same key in two concurrent batches | Exactly one execution |
| H8 | Recoverable error, then retry | Exactly one execution |

Full definitions, refutation criteria and controls are in [`PROTOCOL.md`](PROTOCOL.md). H4–H6 may describe intended behaviour; they are reported as behaviour, not defects, until Fineract maintainers have commented.

## How it is run

The study uses the [Payment Correctness Kit](https://github.com/codeaiforge/payment-correctness-kit) (`pck`), pinned to a tagged version in [`env/versions.lock`](env/). The kit injects faults with Toxiproxy and container kills, and decides every verdict by querying the Fineract database on a separate read-only connection, never from API responses.

Reproduction instructions will be added here with the `prereg-v1` tag.

## Repository layout

| Path | Contents |
| --- | --- |
| `PROTOCOL.md` | Pre-registered protocol (method, hypotheses, controls, statistics) |
| `docs/code-reading.md` | Source analysis of Fineract at the pinned commit |
| `scorecard/` | Payment-Services Scorecard before and after the measurements |
| `env/` | Pinned versions (kit tag, Fineract commit, image digests) |
| `cells/` | Run configurations (database × replicas) |
| `data/` | Seed data |
| `patches/` | Seeded-defect patch used to test the test |
| `results/` | Raw CSV results and generated summaries (never hand-edited) |

## Responsible disclosure

If any measurement shows behaviour that could let someone move, duplicate or lose funds, it is reported privately to `security@apache.org` and withheld from this repository until resolved. See [`SECURITY.md`](SECURITY.md).

## Citing this study

See [`CITATION.cff`](CITATION.cff), or use GitHub's "Cite this repository" button.

## Licence

- Code and configuration: [Apache License 2.0](LICENSE)
- Results, figures and text: [Creative Commons Attribution 4.0](LICENSE-CC-BY-4.0.txt)

See [`NOTICE`](NOTICE).

Apache®, Apache Fineract® and Fineract® are trademarks of the Apache Software Foundation, used here only to identify the software studied.
