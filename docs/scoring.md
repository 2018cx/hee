# Scoring

Points belong to a problem. A formalized original problem gains **+1 point for every full 12 hours it stays
open** (2 points a day), and everyone who made it is credited with that number.

| Problem | Proposer and formalizer | Solver |
| --- | --- | --- |
| **Original** | the problem's points, +1 per 12 hours open | the problem's points when closed |
| **Classic** *(known open problem)* | 0 | 20, 50 or 150 by difficulty level |

- **Clock.** Starts when `problem.lean` or `problem.py` is merged into `main` and stops when the first valid closing
  file is merged. Times are git merge times, the same on the command line and on the website; nothing typed into a
  file counts. A problem closed within 12 hours is worth 0.
- **Drafts.** A plain-text `README.md` claims an idea but earns nothing until someone formalizes it. If the
  formalizer is another person, both the author and the formalizer are credited with the problem's points.
- **Both outcomes count.** The proposer keeps the points whether the statement is later proved or disproved.
- **Holding back a solution** earns more points only for as long as nobody else, including the challenger,
  closes the problem first; there is no other rule against it.
- **Void and self-close.** A voided problem earns 0 for everyone, and so does a problem closed by its own proposer
  or formalizer. Historical archive entries (`historical: true`) are unscored.

## Weekly limit

Each person may add at most **5 new problems in any 7 days**, drafts included. A draft and its later formalization
are the same problem, and formalizing someone else's draft does not count against your limit. Duplicates and
trivial variants are merged into the earlier problem or voided.

## Benchmark and dataset

| Stage | When |
| --- | --- |
| **Candidate** | an original problem has stayed open for 3 days (6 points) |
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
the benchmark; solving a formalized classic problem awards points by its standing (confirmed by a maintainer):

| Level | Points | Criterion | Examples |
| --- | --- | --- | --- |
| 1 · open question | 20 | Posed as open in a paper, thesis, OEIS entry, MathOverflow, or unprized Erdős problem | a question at the end of a paper; an OEIS conjecture |
| 2 · recognized problem | 50 | Well known in its field, open 20+ years, or carrying a prize | Erdős–Straus conjecture; union-closed sets; lonely runner |
| 3 · world-famous problem | 150 | Known far beyond its field and attacked for decades | Collatz conjecture; twin primes; irrationality of `e + π` |

## Examples

- Alice submits `my-conjecture/README.md` as a draft. Bob adds `problem.lean` ten days later, which starts the
  clock. Six days after that Carol merges `proof.lean`: the problem is worth **12** points, credited to Alice, Bob
  and Carol alike. It became a candidate on day 3; if a maintainer accepted it, it is now in the dataset.
- Dave submits a problem with `problem.py` that is disproved by a counterexample after 30 hours: **2** points for
  Dave and the solver, and no benchmark stage.
- Erin shows that `my-conjecture` restates a 1998 theorem: the problem is voided and earns **0** for everyone.
