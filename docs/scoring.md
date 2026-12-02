# Scoring

HEE has one scoring rule, designed to reward **original problems**.

| Problem | Proposer | Solver (proof or disproof) |
| --- | --- | --- |
| **Original** | +1 point per day it stays open (+0.5 per full 12 hours) | the same amount, once it is closed |
| **Classic** (a known open problem) | 0 | 5, 10 or 30 points, by difficulty level |

- The clock starts when a problem is merged into `main` and stops when the closing pull request is opened, so slow
  reviews cost nobody points. All times come from git and GitHub, never from the files themselves.
- A problem closed within 12 hours is worth 0, so trivial problems filter themselves out.
- A proposer keeps the points whether the problem is later proved or disproved, so the aim is a statement that is
  hard to settle either way.
- A voided problem earns nothing for anyone, and closing your own problem earns nothing.
- Historical problems in the archive are unscored.

## Classic difficulty levels

Whoever adds a classic problem chooses its level from its standing in the literature. The AI pre-review checks the
choice and suggests another level if it disagrees; a maintainer settles it before merging.

| Level | Points | Criterion | Examples |
| --- | --- | --- | --- |
| 1 · open question | 5 | Posed as open in a paper, thesis, OEIS entry or MathOverflow question, or an Erdős problem without a prize | a question left open at the end of a recent paper; a conjecture in an OEIS entry; most problems on erdosproblems.com |
| 2 · recognized problem | 10 | Well known in its field, open for 20+ years, or carrying a prize | the Erdős–Straus conjecture; the union-closed sets conjecture; the lonely runner conjecture; the Hadwiger–Nelson problem |
| 3 · world-famous problem | 30 | Known far beyond its field and attacked for decades | the Collatz conjecture; the twin prime conjecture; Goldbach's conjecture; the irrationality of e + π |

## Examples

- Alice's original problem is disproved by Bob after 40 days: Alice 40, Bob 40.
- Carol proves it with a Lean proof after 40 days instead: Alice 40, Carol 40.
- Dave shows it is a 1998 theorem: the problem is voided and earns nothing.
- Erin adds the lonely runner conjecture (level 2): no points. Frank later proves it: Frank 10.
