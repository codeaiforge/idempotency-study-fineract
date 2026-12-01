# env/

`versions.lock` (added before `prereg-v1`) pins everything a run depends on:

- Payment Correctness Kit: release tag (e.g. `v0.2.0`) and its commit SHA
- Apache Fineract®: full commit SHA and container image digest
- PostgreSQL, MariaDB, Toxiproxy, HAProxy: image digests
- Host specification: `host.txt` (CPU, memory, OS, Docker version)

Never use branches, `latest` or short SHAs. Changes after `prereg-v1` require a `PROTOCOL.md` §12 amendment.

`build.sh` builds the two Apache Fineract® images from the pinned commit (kit ADR-0011): the build under test and the seeded-defect build (`patches/break-idempotency.patch`). The `images` workflow runs it and publishes both to `ghcr.io/codeaiforge/fineract`; `versions.lock` pins the digests it prints.
