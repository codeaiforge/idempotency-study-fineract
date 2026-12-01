# Contributing to this study

This is a pre-registered study, so the kinds of contribution are deliberately narrow. The most valuable ones are listed first.

## 1. Reproduce the results

Independent reproduction is the strongest contribution. After publication, run the study on your own hardware following the README, then open an issue titled `Reproduction: <your environment>` with:

- your hardware, OS and Docker version,
- the exact commands you ran,
- your `results/summary.md` (attach, do not commit),
- any differences from the published numbers.

Reproduction reports are cited in the final write-up with your permission.

## 2. Review the method

Before the `prereg-v1` tag, comments on `PROTOCOL.md` are welcome as issues: unclear definitions, missing controls, wrong predictions, untested failure modes. After the tag, method changes are possible only as dated amendments (§12), so raise concerns early.

## 3. Correct the code reading

If `docs/code-reading.md` misreads Fineract's source, open an issue citing file and line at the pinned commit.

## What we cannot accept

- Edits to files under `results/`. Results are produced by the kit and never hand-edited.
- Changes to `PROTOCOL.md` sections 1–11 after `prereg-v1`.
- Vulnerability details in issues or pull requests (see [SECURITY.md](SECURITY.md)).

## Sign-off

All commits must be signed off under the [Developer Certificate of Origin](https://developercertificate.org/) (`git commit -s`). AI-assisted commits carry the trailers `AI-Assisted: true` and `AI-Tool: <tool>`.

## Licence

Code contributions are licensed under Apache 2.0; text and results contributions under CC BY 4.0.
