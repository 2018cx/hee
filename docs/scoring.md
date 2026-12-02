# Scoring

Points belong to a problem, and everyone who made it is credited with that number. A formalized original problem
earns **a point every 12 hours for its first 5 days**; after that its points move in steps:

| Days open | Points | Difficulty tier |
| --- | --- | --- |
| under 3 | 1 for every 12 hours | none |
| 3 to 5 | 1 for every 12 hours (6 to 9) | 1 |
| 5 to 10 | **10** | 2 |
| 10 to 30 | **20** | 3 |
| 30 or more | **50**, the maximum | 4 |

The tier is how long the problem survived; for an open problem it is the tier reached so far.

| Problem | Proposer and formalizer | Solver |
| --- | --- | --- |
| **Original** | the problem's points | the problem's points when closed |
| **Classic** *(known open problem)* | 0 | 20 or 50 by difficulty level |

- **Clock.** Starts when `problem.lean` or `problem.py` is merged into `main` and stops when the first valid closing
  file is merged. Times are git merge times, the same on the command line and on the website; nothing typed into a
  file counts. Points are counted every 12 hours; a problem closed within 12 hours is worth 0.
- **Drafts.** A plain-text `README.md` claims an idea but earns nothing until someone formalizes it. If the
  formalizer is another person, both the author and the formalizer are credited with the problem's points.
- **Both outcomes count.** The proposer keeps the points whether the statement is later proved or disproved.
- **Holding back a solution** pays only at the next step (day 5, 10 or 30) and only if nobody else, including the
  challenger, closes the problem first; there is no other rule against it.
- **Void and self-close.** A voided problem earns 0 for everyone, and so does a problem closed by its own proposer
  or formalizer. Historical archive entries (`historical: true`) are unscored.

## Weekly limit

Each person may add at most **5 new problems in any 7 days**, drafts included. A draft and its later formalization
are the same problem, and formalizing someone else's draft does not count against your limit. Duplicates and
trivial variants are merged into the earlier problem or voided.

## Benchmark and dataset

| Stage | When |
| --- | --- |
| **Candidate** | an original problem has stayed open for 3 days (6 points, tier 1) |
| **Benchmark** | a maintainer has reviewed the candidate once and accepted it; the problem is still open |
| **Dataset** | an accepted problem has been solved, with its machine-checked solution |

The review checks four things: the statement means something, the formal file says what the README says, the
closing rule is sound, and the problem is original. It may include one attempt by frontier models, whose answer
is machine-checked like any other (a Lean proof is compiled against Mathlib). The reviewer is
named on the problem page. A problem solved before reaching 3 days keeps its points but does not enter the dataset.

## Credits

Each problem page lists its proposer, formalizer, first solver, reviewer and points. Credits can be withdrawn by a
public ruling in `maintainers/decisions.json` (for example, a known result or a sock-puppet solution), with the
reason stated.

## Classic difficulty levels

Known open problems from the literature (`tag: classic`) earn nothing when added or formalized and never enter
the benchmark; solving a formalized classic problem awards points by its standing (confirmed by a maintainer), on
the same scale as tiers 3 and 4:

| Level | Points | Criterion | Examples |
| --- | --- | --- | --- |
| 1 · open question | 20 | Posed as open in a paper, thesis, OEIS entry, MathOverflow, or unprized Erdős problem | a question at the end of a paper; an OEIS conjecture |
| 2 · recognized problem | 50 | Well known in its field, open 20+ years, or carrying a prize | Erdős–Straus conjecture; lonely runner; Collatz conjecture; irrationality of `e + π` |

## Examples

- Alice submits `my-conjecture/README.md` as a draft. Bob adds `problem.lean` ten days later, which starts the
  clock. Four days after that Carol merges `proof.lean`: the problem is worth **8** points (tier 1), credited to
  Alice, Bob and Carol alike. It became a candidate on day 3; if a maintainer accepted it, it is now in the dataset.
- Frank's problem is still open after 25 days: it is worth **20** points (tier 3) and becomes worth 50 on day 30.
- Dave submits a problem with `problem.py` that is disproved by a counterexample after 30 hours: **2** points for
  Dave and the solver, and no benchmark stage.
- Erin shows that `my-conjecture` restates a 1998 theorem: the problem is voided and earns **0** for everyone.
