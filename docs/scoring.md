# Scoring

HEE uses one scoring rule built around **formalized original problems**.

| Problem state | Proposer / Formalizer | Solver (proof or disproof) |
| --- | --- | --- |
| **Draft** (`README.md` only) | 0 | — (must be formalized first) |
| **Original** (`problem.lean` or `problem.py`) | +1 point per day open (+0.5 per full 12 h); **split 50 / 50** if draft author and formalizer differ | the full accumulated points |
| **Classic** (known open problem, formalized) | 0 | 5, 10 or 30 points, by difficulty level |

- **Clock.** Starts when `problem.lean` or `problem.py` is merged into `main` and stops when the first valid
  closing pull request is opened. All timestamps come from git and GitHub, never from file contents.
- **Trivial filter.** Any problem closed within 12 hours earns 0 points.
- **Both outcomes count.** Proposer and formalizer keep their points whether the statement is later proved or
  disproved, rewarding genuinely hard open claims rather than one-sided traps.
- **Void & self-close.** A voided problem earns 0 for everyone, and closing a problem you proposed or formalized
  earns 0. Historical archive entries (`historical: true`) are unscored.

## Classic difficulty levels

Known open problems from the literature (`tag: classic`) earn nothing when added or formalized; solving a
formalized classic problem awards points by its standing in the literature (confirmed by a maintainer):

| Level | Points | Criterion | Examples |
| --- | --- | --- | --- |
| 1 · open question | 5 | Posed as open in a paper, thesis, OEIS entry, MathOverflow, or unprized Erdős problem | a question at the end of a paper; an OEIS conjecture |
| 2 · recognized problem | 10 | Well known in its field, open 20+ years, or carrying a prize | Erdős–Straus conjecture; union-closed sets; lonely runner |
| 3 · world-famous problem | 30 | Known far beyond its field and attacked for decades | Collatz conjecture; twin primes; Goldbach; irrationality of `e + π` |

## Examples

- Alice submits `HEE-0042/README.md` (draft). Ten days later Bob adds `HEE-0042/problem.lean` (clock starts). Forty
  days after Bob's formalization, Carol submits `proof.lean`: Alice earns **20**, Bob earns **20**, Carol earns **40**.
- If Alice submitted `README.md` + `problem.lean` herself and Carol solved it after 40 days: Alice **40**, Carol **40**.
- Dave proves `HEE-0042` was already a published 1998 theorem via a Challenge issue: voided, **0** for everyone.
