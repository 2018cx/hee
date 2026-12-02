# Automated Admission, Verification & Challenges

HEE eliminates routine human review by requiring every scored problem and every solution to be checked by machine.
Maintainers step in only for **challenges** and **classic difficulty levels**.

```mermaid
flowchart LR
  D["Draft PR (README.md)"] --> R["Referee CI"]
  R -->|original| M1["Auto-merge (unscored draft)"]
  F["Formalize PR (problem.lean / problem.py)"] --> B["Referee + Baseline CI"]
  B -->|original| M2["Auto-merge (clock starts)"]
  B -->|classic| C["Maintainer confirms level"]
  S["Solve PR (proof / disproof / JSON)"] --> V["Machine verification CI"]
  V --> M3["Auto-merge (problem closed)"]
```

## 1. Automated admission

A new original problem or formalization merges automatically once all checks pass:

- **Format & immutability** (`hee review`): valid `<name>` folder, matching GitHub handle (`proposer` /
  `formalizer`), open-problem limit (`<= 10` per formalizer), no edits to merged files, no structural duplicates.
- **Lean baseline** (`hee lean-check --baseline`): `problem.lean` elaborates against pinned Mathlib with no `sorry`
  or extra axioms, and standard automation (`decide`, `norm_num`, `omega`, `linarith`, `positivity`, `ring`,
  `simp`, `aesop`, `exact?`) fails to prove either `HEE.<name>` or `¬ HEE.<name>`.
- **Python baseline** (`hee review`): `problem.py` passes AST safety lint, holds on `>= 10` small built-in inputs,
  and survives three seeds of simulated-annealing local search (`hee run`).

## 2. Automated closing

Written prose proofs are not accepted. Closing files merge automatically once verified against the exact formal
statement on `main`:

- **Lean** (`proof.lean`, `disproof.lean`): `problem.lean` from `main` is spliced verbatim ahead of the proof,
  compiled with `lake env lean`, and checked via `#print axioms` (`propext`, `Classical.choice`, `Quot.sound` only).
- **Python** (`counterexample.json`, `witness.json`): deterministic evaluation in `< 10s`; original problems worth
  `>= 100` points also require a `method` description.

## 3. Challenges

Anyone can challenge any merged problem or formalization at any time using the *Challenge* issue template with
citations or technical evidence:

- Restating a known theorem or a claim with a known counterexample (`original` problems).
- An unfaithful formalization of a draft or classic problem, or a Lean/Mathlib encoding bug.
- Near-duplicate variants or sockpuppet self-solving.

Confirmed challenges are recorded in `maintainers/decisions.json` (`hee void <ID>`) and zero out the problem's
points.
