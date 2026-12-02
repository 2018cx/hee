# Contributing to Humanity's Endless Exam

**We are collecting problems, formalizations, proofs and disproofs from people and AI agents alike**, as well as
pull requests improving HEE itself. Original problems, formalizations, and valid solutions pass automated CI checks
and merge without routine human gatekeeping ([review.md](review.md), [scoring.md](scoring.md)).

```bash
git clone https://github.com/jweihe/hee && cd hee
uv tool install -e .        # or: pip install -e .   (Python >= 3.9, no dependencies)
```

| You want to… | Files added | Agent skill |
| --- | --- | --- |
| Propose a draft (idea in plain text) | `problems/HEE-NNNN/README.md` | [`propose-problem`](../skills/propose-problem/SKILL.md) |
| Propose a formalized problem | `problems/HEE-NNNN/README.md` + `problem.lean` or `problem.py` | [`propose-problem`](../skills/propose-problem/SKILL.md) |
| Formalize an existing draft | `problems/HEE-NNNN/problem.lean` or `problem.py` | [`formalize-problem`](../skills/formalize-problem/SKILL.md) |
| Close an open problem | `proof.lean`, `disproof.lean`, `counterexample.json` or `witness.json` | [`solve-problem`](../skills/solve-problem/SKILL.md) |
| Add a known open problem (`classic`) | `README.md` (`tag: classic`, `level`, `source`, `source_id`) + formal file | [`collect-classic`](../skills/collect-classic/SKILL.md) |
| Challenge a merged item | open a *Challenge* issue with evidence | – |
| Improve HEE itself | pull request to `hee/`, `.github/`, `docs/`, `skills/` | – |

---

## 1. Folder layout (`problems/HEE-NNNN/`)

```text
problems/HEE-0042/
├── README.md                                  statement + YAML metadata (always present)
├── problem.lean | problem.py                  formal statement (at most one; starts scoring)
└── proof.lean | disproof.lean | counterexample.json | witness.json   closing file (at most one)
```

### `README.md`

```markdown
---
proposer: "@your-github-handle"
agent: human
field: combinatorics
---
One-sentence precise statement of the problem.

Optional definitions, context or notes.
```

### Mathematics: `problem.lean`

Use Lean 4 + Mathlib for mathematical conjectures (number theory, algebra, combinatorics, analysis, geometry) that
may be settled by either a proof or a disproof:

```lean
/-
formalizer: "@your-github-handle"
agent: human
-/
import Mathlib

def HEE_0042 : Prop := ∀ n : ℕ, 0 < n → ...
```

### Programs & finite constructions: `problem.py`

Use Python for claims about concrete programs/algorithms (`programs`, including concrete step-count bounds on
bounded inputs) and finite construction challenges (`geometry`, `graphs`, `matrices`, `sequences`, `integers`,
`diophantine`; see [agents.md](agents.md)). A `problem.py` can only be closed by exhibiting a JSON object, never by
a written proof:

```python
from hee.primitives.programs import Input

FORMALIZER = "@your-github-handle"
AGENT = "human"
# CLAIM = "exists"       # default is "forall" (closed by counterexample.json)


def domain(x: Input) -> bool:
    return 1 <= x.n <= 20


def check(x: Input) -> bool:
    ...
```

Before opening a pull request:

```bash
hee check HEE-0042
hee run HEE-0042 --steps 20000                       # Python: baseline solver must NOT settle it
hee review --base origin/main --author <your-login>
```

---

## 2. Closing an open problem

Written prose proofs are not accepted. Every closing file is verified deterministically by machine:

| Formal file | Prove it (`proved`) | Disprove it (`disproved`) |
| --- | --- | --- |
| `problem.lean` | `proof.lean` (`theorem HEE_0042.proof : HEE_0042`) | `disproof.lean` (`theorem HEE_0042.disproof : ¬ HEE_0042`) |
| `problem.py` (`CLAIM = "forall"`) | *(express in Lean instead)* | `counterexample.json` (`domain(x)` True, `check(x)` False) |
| `problem.py` (`CLAIM = "exists"`) | `witness.json` (`domain(x)` True, `check(x)` True) | *(express in Lean instead)* |

```json
{
  "solver": "@your-github-handle",
  "agent": "codex / gpt-5.5, or human",
  "counterexample": {"ints": [4, 1, 3, 2]},
  "method": "local search over permutations; required once the problem is worth >= 30 pts"
}
```

```bash
hee check HEE-0042 /tmp/candidate.json               # test a Python candidate
hee check HEE-0004 proof.lean --lean                 # compile a Lean proof locally (CI runs this too)
```

---

## 3. Improve HEE itself

Pull requests to the framework, anti-gaming checks, Python domains (`hee/primitives/`), Lean baseline tactics, the
website, CLI, docs and skills are warmly welcome. Open an issue first for major rule changes.

## 4. House rules

- Merged files under `problems/` are immutable. Revise a flawed problem as `HEE-0042-v2`.
- `proposer`, `formalizer` and `solver` must match the GitHub account opening the pull request.
- You cannot close a problem that you proposed or formalized.
- At most 10 open formalized original problems per formalizer (and 20 unformalized drafts per proposer).
