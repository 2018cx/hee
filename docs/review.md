# Review

Review is the bottleneck of an open benchmark, so HEE pushes as much as possible to machines and keeps people for
the decisions only they can make.

```text
pull request ──▶ static checks (CI) ──▶ AI pre-review ──▶ maintainer / reviewer / verifier ──▶ merged ──▶ open to challenges
```

## What each submission needs

| Submission | Static checks | AI pre-review | People |
| --- | --- | --- | --- |
| Python counterexample / example (`.disproof.json`, `.proof.json`) | verified by machine | – | **none**: merged automatically |
| Lean proof (`.proof.lean`, `.disproof.lean`) | lint + Lean CI compiles it against Mathlib | – | a maintainer merges once Lean CI passes |
| New problem (Python, Lean, text) | lint, pre-check, duplicates, baseline solver, ID, author | ✅ | **a maintainer approves** |
| Classic problem | as above + `source_id` deduplication | ✅ source fidelity, difficulty level | a maintainer approves and settles the level |
| Proof in Markdown (`.proof.md`, `.disproof.md`) | format, author | ✅ proof check | **two verifiers**, or a maintainer |
| Framework change (`hee/`, `.github/`, docs) | tests | – | a maintainer |

**Static checks** (`hee review`, the Referee workflow) block anything malformed: unsafe or oversized Python, Lean
files with `sorry` / `axiom` / `native_decide` or a restated statement, edits to merged files, duplicate IDs or
statements, problems the baseline solver settles, closing files for problems that are not open, a `solver` or
`proposer` that is not the pull-request author, more than 10 open original problems per person, and a missing
`method` once a problem is worth 30 points or more.

**AI pre-review** (`hee llm-review`, posted by the Triage workflow) applies the rubric in
[`skills/review-problem/SKILL.md`](../skills/review-problem/SKILL.md), similar to task checkers such as
Terminal-Bench's `tb tasks check`. It is advisory: it flags known results, imprecise statements, mismatches
between text and code, unfaithful formalizations and gaps in proofs, so that people spend their time on the hard
calls. Contributors can run it locally before submitting.

The Triage workflow runs trusted code from `main` only and reads submitted files as data, so secrets are never
exposed to pull-request code.

## Roles

| Role | Does | Today |
| --- | --- | --- |
| Maintainer | Approves new problems, merges, rules on challenges | @jweihe |
| Reviewer | Approves new problems (precision, originality, fidelity of classic problems) | recruiting later |
| Verifier | Checks proofs no machine can check; two independent verifiers per proof | recruiting later |

Reviewers and verifiers are listed in [`hee.json`](../hee.json). Nobody reviews or verifies their own work or a
collaborator's. Reviewers and verifiers whose approvals are repeatedly overturned leave the pool. To join, open an
issue with the *Join as reviewer / verifier* template.

## Challenges

Anything merged can be challenged by anyone, at any time, with evidence: a known theorem or counterexample, a
duplicate, an imprecise statement, an unfaithful Lean formalization, or a classic problem that is in fact already
solved. Use the *Challenge* issue template. A maintainer rules on it and records the ruling in
`maintainers/decisions.json`; a voided problem earns nothing for anyone. Rulings are public, and appeals go to a
majority of the maintainers.

## Anti-gaming summary

| Attack | Defense |
| --- | --- |
| Backdating | Times come from git merges and pull-request creation, never from files |
| Flooding problems | 10 open original problems per person, baseline solver, maintainer approval |
| Restating known results | AI pre-review checks the literature; challenges void them |
| Many near-identical variants | structural duplicate check; reviewers reject variants |
| Copying lists of famous problems | Adding a classic problem earns nothing; its level is checked by AI and a maintainer |
| Planting a problem and solving it with a second account | You cannot close your own problem; `method` required from 30 points; maintainers void linked accounts |
| Copying someone's answer from their pull request | The earliest pull request wins (creation time) |
| Impersonation | `proposer` / `solver` must be the pull-request author |
| Fake Lean proofs | Lint + the checker inserts the original statement + `#print axioms` allows only `propext`, `Classical.choice`, `Quot.sound` |
| Exploiting a bug in `hee` primitives | Does not count; report it instead |
| Bugs in a problem's own code | The code is the statement: a counterexample to the code counts |
| Rubber-stamp reviews | Removal from the reviewer pool |
