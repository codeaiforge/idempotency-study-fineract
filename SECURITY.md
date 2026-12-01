# Security and responsible disclosure

## Findings about Apache Fineract®

This study deliberately pushes Fineract's money-moving APIs into failure states. If a measurement shows behaviour that could let someone **move, duplicate or lose funds**, beyond documented or intended behaviour:

1. It is **not** published in this repository: not in results, commits, issues or pull requests.
2. It is reported privately to the Apache Security Team at **security@apache.org**, following the [ASF vulnerability handling process](https://www.apache.org/security/).
3. It is published only after the Fineract project has resolved it or agreed to disclosure, and with the agreed wording.

Behaviour that is documented or intended (for example, no protection when a client sends no idempotency key) is not a vulnerability and is reported normally.

If you find such behaviour while reproducing this study, follow the same steps and do not open a public issue here.

## Issues in this repository's own code

Email **dsofianos@codeaiforge.com** with the subject `SECURITY: idempotency-study-fineract`. You will receive an acknowledgement within 5 working days.

## Safe use

Run this study only against containers it starts itself. Never point it at a Fineract instance holding real customer data.
