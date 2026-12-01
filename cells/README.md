# cells/

One YAML file per experimental cell, passed to `pck` with `--config`. Cell IDs follow the kit's format, e.g. `fineract-postgres-r1`, `fineract-mariadb-r3`, `reference-postgres-r1`.

Each file sets: target, database, replica count, client timeout (5 s), retry policy (max 5 attempts, exponential backoff with 100 ms base and full jitter) and n per scenario, exactly as in `PROTOCOL.md` §5 and §8.

Added before `prereg-v1`; frozen afterwards except by amendment.
