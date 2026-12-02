"""Automated pull-request referee: `hee review --base origin/main`.

Rules for changes under `problems/`:

* Files already on the base branch are immutable (no edits, renames or deletions). Fix a merged
  problem by proposing a new version such as `HEE-G-0042-v2`.
* A new `<ID>.py` must lint, pass the pre-check, use a fresh well-formed ID, not duplicate an existing
  problem, and survive the baseline solver (`hee run`).
* A new `<ID>.solution.json` / `<ID>.proof.md` must target a problem that is already open on the base
  branch. Solutions are verified by machine; proofs additionally need a maintainer's review.
"""

from __future__ import annotations

from pathlib import Path
import subprocess
from typing import Dict, List, Set, Tuple

from hee.arena import iter_problem_files
from hee.sandbox import fingerprint, load_problem, read_proof, read_solution, search_solution, validate_problem

BASELINE_SEEDS = (7, 11, 23)


def _git_lines(repo_root: Path, *args: str) -> List[str]:
    out = subprocess.check_output(["git", *args], cwd=str(repo_root), text=True)
    return [ln for ln in out.splitlines() if ln.strip()]


def _stem(path: str) -> str:
    name = path.rsplit("/", 1)[-1]
    for suffix in (".solution.json", ".proof.md", ".py"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return name


def review_changes(repo_root: Path, base: str, baseline_steps: int = 5000) -> Tuple[List[str], List[str]]:
    """Return (errors, notes) for the diff between `base` and HEAD."""
    changes = [
        ln.split("\t", 1)
        for ln in _git_lines(repo_root, "diff", "--name-status", "--no-renames", f"{base}...HEAD", "--", "problems")
    ]
    base_files: Set[str] = set(_git_lines(repo_root, "ls-tree", "-r", "--name-only", base, "--", "problems"))
    base_problems: Dict[str, str] = {_stem(p): p for p in base_files if p.endswith(".py")}
    base_closed: Set[str] = {_stem(p) for p in base_files if p.endswith((".solution.json", ".proof.md"))}

    errors: List[str] = []
    notes: List[str] = []
    if not changes:
        notes.append("No changes under problems/.")
        return errors, notes

    all_problems = {p.stem: p for p in iter_problem_files(repo_root)}
    closing_in_pr: Dict[str, str] = {}

    for status, path in changes:
        stem = _stem(path)
        if status != "A":
            if path in base_files:
                errors.append(f"{path}: merged files are immutable (status {status}). Propose `{stem}-v2` instead.")
            else:
                errors.append(f"{path}: unexpected change status {status}.")
            continue

        full = repo_root / path
        try:
            if path.endswith(".py"):
                rep = validate_problem(full)
                prob = load_problem(full)
                twins = [p for s, p in all_problems.items() if s == stem and p != full]
                if twins:
                    raise ValueError(f"ID {stem} is already used by {twins[0].relative_to(repo_root)}.")
                fp = fingerprint(prob)
                for other_stem, other in all_problems.items():
                    if other != full and fingerprint(load_problem(other)) == fp:
                        raise ValueError(f"duplicates {other_stem} (same domain(x) and check(x)).")
                if prob.historical:
                    notes.append(f"{path}: historical archive entry (unscored); needs maintainer review.")
                    continue
                for seed in BASELINE_SEEDS:
                    hit = search_solution(prob, steps=baseline_steps, seed=seed)
                    if hit is not None:
                        raise ValueError(
                            f"the baseline solver breaks it at step {hit['step']} (seed {seed}): {hit['solution']}. "
                            "Ranked problems must survive `hee run`."
                        )
                notes.append(f"{path}: new problem OK (pre-check {rep['precheck']}, survived baseline x{len(BASELINE_SEEDS)}).")

            elif path.endswith((".solution.json", ".proof.md")):
                if stem not in base_problems:
                    raise ValueError(f"{stem} is not an open problem on {base}; propose the problem in its own PR first.")
                if stem in base_closed:
                    raise ValueError(f"{stem} is already closed on {base}.")
                if stem in closing_in_pr:
                    raise ValueError(f"{stem} is closed twice in this PR ({closing_in_pr[stem]}).")
                closing_in_pr[stem] = path
                prob = load_problem(repo_root / base_problems[stem])
                if path.endswith(".solution.json"):
                    info = read_solution(prob, full)
                    notes.append(f"{path}: verified solution by {info['solver']} (complexity {info['eval']['complexity']}).")
                else:
                    info = read_proof(prob, full)
                    notes.append(f"{path}: proof by {info['solver']} is well-formed. A maintainer must review it before merge.")
            else:
                raise ValueError("only <ID>.py, <ID>.solution.json and <ID>.proof.md may be added under problems/.")
        except Exception as exc:  # noqa: BLE001 - every failure becomes a review error
            errors.append(f"{path}: {exc}")

    return errors, notes
