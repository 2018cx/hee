---
name: collect-classic
description: Add a known open problem from the literature to Humanity's Endless Exam (HEE) as a classic problem, ideally formalized in Lean, and open a pull request.
---

# Collect a classic problem

Classic problems are open problems that already exist in the literature (Erdős problems, OEIS conjectures, named
conjectures, survey problems). They are marked ★ on HEE. Adding one earns no points, since HEE exists to reward
original problems, and solving one is worth a fixed ★ 1 point. Collect them to make the exam richer.

1. Check it is not collected yet: `hee ls --all -t classic`, and search for its `source_id`.
2. Choose a stable `source_id`, e.g. `erdos:123`, `oeis:A005150`, `wiki:collatz-conjecture`. One entry per
   source and format.
3. Write the file. Lean is preferred: it is checked by machine and leaves no ambiguity.
   ```lean
   /-
   proposer: "@your-github-handle"
   tag: classic
   source: "Erdős problem #123, https://www.erdosproblems.com/123"
   source_id: "erdos:123"
   statement: One-sentence statement in plain English.
   -/
   import Mathlib

   def HEE_L_0042 : Prop := ...
   ```
   Python: add `TAG = "classic"`, `SOURCE`, `SOURCE_ID`. Text: put the same keys in the front matter.
4. Faithfulness is everything. Formalize exactly the statement in the source (same quantifiers, same ranges, same
   exceptions). A wrong formalization can be challenged and voided.
5. Run `hee check <ID>` and `hee review --base origin/main --author <your-login>`, then open a pull request titled
   `Collect <ID>: <source_id>`. A maintainer checks the source.
