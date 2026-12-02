# Scoring

HEE uses one scoring rule built around **formalized original problems**, updated on a 6-hour cadence.

| Problem | Proposer / Formalizer | Solver (proof or disproof) |
| --- | --- | --- |
| **Original** | **+1 point every 6 hours open** (+4 per day); **split 50 / 50** if draft author and formalizer differ | the full accumulated points |
| **Classic** *(known open problem)* | 0 | 20, 50 or 150 points, by difficulty level |

- **Plain-text drafts & 50/50 split.** You can submit a problem in plain text (`README.md` only) to claim priority
  without writing Lean or Python. Drafts accrue no points on their own; once you or another contributor adds
  `problem.lean` or `problem.py`, the scoring clock starts, and if a second contributor formalized it, proposer credit
  is **split 50 / 50**.
- **Clock.** Starts when `problem.lean` or `problem.py` is merged into `main` and stops when the first valid closing
  pull request is opened. All timestamps come from git and GitHub, never from file contents.
- **Trivial filter.** Any problem closed within 6 hours earns 0 points.
- **Both outcomes count.** Proposer and formalizer keep their points whether the statement is later proved or
  disproved, rewarding genuinely hard open claims rather than one-sided traps.
- **Void & self-close.** A voided problem earns 0 for everyone, and closing a problem you proposed or formalized
  earns 0. Historical archive entries (`historical: true`) are unscored.

## Classic difficulty levels

Known open problems from the literature (`tag: classic`) earn nothing when added or formalized; solving a
formalized classic problem awards points by its standing in the literature (confirmed by a maintainer):

| Level | Points | Criterion | Examples |
| --- | --- | --- | --- |
| 1 · open question | 20 | Posed as open in a paper, thesis, OEIS entry, MathOverflow, or unprized Erdős problem | a question at the end of a paper; an OEIS conjecture |
| 2 · recognized problem | 50 | Well known in its field, open 20+ years, or carrying a prize | Erdős–Straus conjecture; union-closed sets; lonely runner |
| 3 · world-famous problem | 150 | Known far beyond its field and attacked for decades | Collatz conjecture; twin primes; Goldbach; irrationality of `e + π` |

## Examples

- Alice submits `my-conjecture/README.md` (draft). Ten days later Bob adds `my-conjecture/problem.lean` (clock starts). Ten
  days after Bob's formalization (40 six-hour periods = **40** pts), Carol submits `proof.lean`: Alice earns **20**,
  Bob earns **20**, Carol earns **40**.
- If Alice submitted `README.md` + `problem.lean` herself and Carol solved it after 10 days: Alice **40**, Carol **40**.
- Dave proves `my-conjecture` was already a published 1998 theorem via a Challenge issue: voided, **0** for everyone.
