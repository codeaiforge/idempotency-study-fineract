# CLAUDE.md — Guidelines for Claude Code in this repository

This repository holds a **pre-registered scientific study** of Apache Fineract®. Its value depends entirely on the record showing that the method was fixed before the data existed, and that the data was not touched afterwards. Read `README.md` and `PROTOCOL.md` before your first change in a session.

## Invariants

If a task conflicts with any of these, stop and ask.

1. **No runs before `prereg-v1`.** Never execute an experimental run (`pck controls` or `pck run` with study configurations) while the tag `prereg-v1` does not exist. Check with `git tag -l prereg-v1`.
2. **The protocol is frozen after `prereg-v1`.** After the tag, `PROTOCOL.md` may change only by adding a row to §12 Amendments (date, section, change, reason). Never edit sections 1–11 after the tag. CI enforces this.
3. **Results are written once.** Files under `results/` are produced by `pck` and never edited, reformatted, renamed or deleted by hand. To correct a result, re-run and record an amendment.
4. **Report everything.** Every cell defined in `PROTOCOL.md` is reported, including null results and refuted predictions. Never drop, filter or re-run a cell selectively to change a verdict.
5. **Predictions are not "fixed".** If a result contradicts a prediction, report it. Never change a prediction, threshold or sample size to match a result.
6. **Pinned, not floating.** `env/versions.lock` pins the kit to a tag and Fineract to a full commit SHA and image digest. Never point to a branch, `latest` or a short SHA.
7. **Responsible disclosure.** If a run shows behaviour that could let someone move, duplicate or lose funds, do not write it into results, commits, issues or pull requests. Stop and tell the maintainer; follow `SECURITY.md`.

## Language and claims

- Write "the measurements show", never "Fineract is broken". H4–H6 are "behaviour", not "bugs", until maintainers comment.
- "Apache Fineract®" on first mention in each document. Never imply affiliation with or endorsement by the ASF.
- Every factual claim about Fineract's code cites file and line at the pinned commit, as in `docs/code-reading.md`.

## Commits and pull requests

- Conventional Commits; scope by area: `docs(protocol)`, `docs(code-reading)`, `data(results)`, `build(env)`, `ci`.
- Every commit is signed off (`git commit -s`) and carries the trailers `AI-Assisted: true` and `AI-Tool: claude-code` when you author it.
- The maintainer works alone: changes are committed directly to `main`, without pull requests. Pull requests are for outside contributors.
- Changes to `PROTOCOL.md`, `env/versions.lock`, `cells/` or `results/` are **high risk**: say so in the commit body (`High risk (<area>): needs human review`), and tell the maintainer before pushing them.
- Results are committed in their own commits, separate from any analysis or text changes, with the exact `pck` command in the commit body.

## When to stop and ask

- Any action that would break an invariant above.
- A run fails, hangs or produces a control failure.
- A result contradicts a prediction (report it; do not interpret it alone).
- Anything touching disclosure.
