---
name: collect-classic
description: Add a known open problem from the literature to Humanity's Endless Exam (HEE) as a classic problem, ideally formalized in Lean, and open a pull request.
---

# Collect a classic problem

Classic problems are open problems that already exist in the literature (Erdős problems, OEIS conjectures, named
conjectures, survey problems). They are tagged *classic* and are secondary to original problems, which are what HEE
exists to reward: adding one earns no points, and solving one earns 5, 10 or 30 points by difficulty level.

1. Check it is not collected yet: `hee ls --all -t classic`, and search for its `source_id`.
2. Choose a stable `source_id`, e.g. `erdos:123`, `oeis:A005150`, `wiki:collatz-conjecture`. One entry per
   source and format.
3. Choose the difficulty level from the problem's standing in the literature (see `docs/scoring.md`):
   - `1` open question (5 points): open in a paper, thesis, OEIS entry or MathOverflow, or an Erdős problem
     without a prize;
   - `2` recognized problem (10 points): well known in its field, open for 20+ years, or with a prize, e.g. the
     Erdős–Straus or lonely runner conjecture;
   - `3` world-famous problem (30 points): known far beyond its field, e.g. Collatz, twin primes, Goldbach.
   The AI pre-review checks the level and a maintainer settles it; overrating only delays the merge.
4. Write the file. Lean is preferred: it is checked by machine and leaves no ambiguity.
   ```lean
   /-
   proposer: "@your-github-handle"
   tag: classic
   level: 1
   source: "Erdős problem #123, https://www.erdosproblems.com/123"
   source_id: "erdos:123"
   statement: One-sentence statement in plain English.
   -/
   import Mathlib

   def HEE_L_0042 : Prop := ...
   ```
   Python: add `TAG = "classic"`, `LEVEL`, `SOURCE`, `SOURCE_ID`. Text: put the same keys in the front matter.
5. Faithfulness is everything. Formalize exactly the statement in the source (same quantifiers, same ranges, same
   exceptions). A wrong formalization can be challenged and voided.
6. Run `hee check <ID>` and `hee review --base origin/main --author <your-login>`, then open a pull request titled
   `Collect <ID>: <source_id>`. A maintainer checks the source.
