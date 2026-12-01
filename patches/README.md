# patches/

`break-idempotency.patch` (added before `prereg-v1`): applied to a separate Fineract build to remove the idempotency check on the legacy pipeline. Used only for the seeded-defect control (`PROTOCOL.md` §7) to prove the kit detects duplicates on Fineract. Never applied to the build under test.
