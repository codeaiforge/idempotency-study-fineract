# cells/

A cell is set by `pck`'s flags, not a file (kit ADR-0016): `--target`, `--db`, `--replicas` and, for Apache Fineract®, `--endpoint`. The kit derives the cell id from them: `<target>-<db>-r<replicas>`, then `-<endpoint>`. Client timeout (5 s) and retry policy (max 5 attempts, exponential backoff with 100 ms base and full jitter) are fixed in the kit and are not flags, so no cell can change them.

| Cell | Flags |
| --- | --- |
| `fineract-postgres-r1-repayment` | `--target fineract --db postgres --replicas 1 --endpoint repayment` |
| `fineract-postgres-r1-deposit` | `--target fineract --db postgres --replicas 1 --endpoint deposit` |
| `fineract-postgres-r1-transfer` | `--target fineract --db postgres --replicas 1 --endpoint transfer` |
| `fineract-postgres-r3-repayment` | `--target fineract --db postgres --replicas 3 --endpoint repayment` |
| `fineract-postgres-r3-deposit` | `--target fineract --db postgres --replicas 3 --endpoint deposit` |
| `fineract-postgres-r3-transfer` | `--target fineract --db postgres --replicas 3 --endpoint transfer` |
| `fineract-mariadb-r1-repayment` | `--target fineract --db mariadb --replicas 1 --endpoint repayment` |
| `fineract-mariadb-r1-deposit` | `--target fineract --db mariadb --replicas 1 --endpoint deposit` |
| `fineract-mariadb-r1-transfer` | `--target fineract --db mariadb --replicas 1 --endpoint transfer` |
| `fineract-mariadb-r3-repayment` | `--target fineract --db mariadb --replicas 3 --endpoint repayment` |
| `fineract-mariadb-r3-deposit` | `--target fineract --db mariadb --replicas 3 --endpoint deposit` |
| `fineract-mariadb-r3-transfer` | `--target fineract --db mariadb --replicas 3 --endpoint transfer` |
| `reference-postgres-r1` | `--target reference --db postgres --replicas 1` (H1–H4 and H6 only) |

Every cell runs `pck run <F1-Sn> <flags> --n <n>` for each of its hypotheses, with n from `PROTOCOL.md` §8: 3,000, except 1,000 for H5 (F1-S5) and 300 for H6 (F1-S6). Each `pck run` runs the controls C0 and F1-S3 first, at the same n, so there is no separate `pck controls` step; H3 is read from those controls.

Each of the 12 Fineract cells also runs as a seeded-defect cell, `<cell>-seeded-defect`, for the control in `PROTOCOL.md` §7: the same flags plus `--seeded-defect`, `pck run F1-S2 <flags> --seeded-defect --n 1000`, controls first as in every run. It passes when the kit reports at least one duplicate.

Frozen by `prereg-v1`; changed afterwards only by a `PROTOCOL.md` §12 amendment.
