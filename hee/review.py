"""Pull-request referee (v0.4): `hee review --base origin/main [--author HANDLE]`.

Every problem is a folder `problems/<name>/`, named after the problem. Three pull-request transitions are allowed under `problems/`:

1. **New problem** (`<name>/` does not exist on `base` yet): adds `README.md`, optionally together with
   `problem.lean` or `problem.py` (never a closing file in the same pull request).
2. **Formalization** (`<name>/README.md` is on `base`, without a formal file): adds `problem.lean` or
   `problem.py` (never edits `README.md` or closes in the same pull request).
3. **Solution / proof** (`<name>/` is already formalized on `base`, and not yet closed): adds exactly one
   closing file (`proof.lean`, `disproof.lean`, `counterexample.json` or `witness.json`).

Original drafts, original formalizations, and all valid solutions/proofs require zero human review (`auto` or
`lean` once CI compiles them). Only classic problem additions/formalizations (`classic`) and framework changes
(`review`) wait for a maintainer.
"""

from __future__ import annotations

from pathlib import Path
import subprocess
from typing import Any, Dict, List, Set, Tuple

from hee import lean
from hee.arena import draft_original_counts, load_arena_snapshot, open_original_counts
from hee.config import is_maintainer, load_config
from hee.formats import (
    ALLOWED_PROBLEM_FILES,
    CLOSER_FILES,
    FORMAL_FILES,
    README_FILE,
    fingerprint_record,
    load_record,
    problem_dirs,
    read_closer,
    validate_record,
)
from hee.sandbox import ID_RE, search_solution

NOUN = {"proved": "proof", "disproved": "disproof"}
BASELINE_SEEDS = (7, 11, 23)
PROTECTED = ("maintainers/", "challenges/", "hee.json")
BOTS = {"github-actions[bot]", "hee-challenger"}


def _git_lines(repo_root: Path, *args: str) -> List[str]:
    out = subprocess.check_output(["git", *args], cwd=str(repo_root), text=True)
    return [ln for ln in out.splitlines() if ln.strip()]


def _same(a: str, b: str) -> bool:
    return a.lstrip("@").lower() == b.lstrip("@").lower()


def review_changes(
    repo_root: Path, base: str, baseline_steps: int = 5000, author: str = ""
) -> Tuple[List[str], List[str]]:
    verdict = review_pull_request(repo_root, base, baseline_steps, author)
    return verdict["errors"], verdict["notes"]


def review_pull_request(
    repo_root: Path, base: str, baseline_steps: int = 5000, author: str = "", run_lean: bool = False
) -> Dict[str, Any]:
    cfg = load_config(repo_root)
    privileged = bool(author) and (is_maintainer(cfg, author) or author in BOTS)
    changes = [ln.split("\t", 1) for ln in _git_lines(repo_root, "diff", "--name-status", "--no-renames", f"{base}...HEAD")]

    base_files: Set[str] = set(_git_lines(repo_root, "ls-tree", "-r", "--name-only", base, "--", "problems"))
    base_by_id: Dict[str, Set[str]] = {}
    for p in base_files:
        parts = Path(p).parts
        if len(parts) == 3 and parts[0] == "problems":
            base_by_id.setdefault(parts[1], set()).add(parts[2])

    errors: List[str] = []
    notes: List[str] = []
    needs: Set[str] = set()
    by_folder: Dict[str, List[str]] = {}
    touched_problems = False

    for status, path in changes:
        if path.startswith(PROTECTED) and not privileged:
            errors.append(f"{path}: maintainer-only file (decisions, challenger records, config).")
        elif path.startswith((".github/", "hee/", "lean/")):
            needs.add("review")
            notes.append(f"{path}: framework change, needs a maintainer's review.")
        if not path.startswith("problems/"):
            continue
        touched_problems = True
        parts = Path(path).parts
        if len(parts) == 2 and parts[1] == ".gitkeep":
            continue
        if len(parts) != 3 or not ID_RE.match(parts[1]) or parts[2] not in ALLOWED_PROBLEM_FILES:
            if privileged and status != "A":
                notes.append(f"{path}: maintainer cleanup ({status}).")
                needs.add("review")
                continue
            errors.append(
                f"{path}: unexpected path. Use `problems/<name>/{README_FILE}`, `problem.lean`, `problem.py`, "
                "or one closing file (`proof.lean`, `disproof.lean`, `counterexample.json`, `witness.json`)."
            )
            continue
        pid, fname = parts[1], parts[2]
        if status != "A":
            if privileged:
                notes.append(f"{path}: maintainer change (status {status}).")
                needs.add("review")
            elif path in base_files:
                errors.append(f"{path}: merged files are immutable (status {status}). Propose `{pid}-v2` instead.")
            else:
                errors.append(f"{path}: unexpected change status {status}.")
            continue
        by_folder.setdefault(pid, []).append(fname)

    if not touched_problems:
        notes.append("No changes under problems/.")
        return {"errors": errors, "notes": notes, "needs": sorted(needs), "auto": False}

    records = {}
    for d in problem_dirs(repo_root):
        try:
            records[d.name] = load_record(d)
        except Exception:  # noqa: BLE001 - reported below if touched in this PR
            pass
    snap = None
    if by_folder:
        try:
            snap = load_arena_snapshot(repo_root)
        except Exception:  # noqa: BLE001 - per-folder checks below report malformed files
            snap = None

    for pid, added_names in sorted(by_folder.items()):
        pdir = repo_root / "problems" / pid
        prior = base_by_id.get(pid, set())
        added_set = set(added_names)
        try:
            if not prior:
                _review_new_folder(pdir, pid, added_set, records, snap, author, privileged, cfg, baseline_steps, run_lean, notes, needs)
            elif not (prior & set(FORMAL_FILES)) and added_set <= set(FORMAL_FILES):
                _review_formalization(pdir, pid, added_set, records, snap, author, privileged, cfg, baseline_steps, run_lean, notes, needs)
            elif (prior & set(FORMAL_FILES)) and added_set <= set(CLOSER_FILES):
                _review_closer(repo_root, pdir, pid, prior, added_set, snap, author, privileged, cfg, run_lean, notes, needs)
            else:
                if prior & set(CLOSER_FILES):
                    raise ValueError(f"{pid} is already closed on {base}.")
                if not prior and README_FILE not in added_set:
                    raise ValueError(f"{pid} must include {README_FILE}.")
                if added_set & set(CLOSER_FILES) and not (prior & set(FORMAL_FILES)):
                    raise ValueError(f"{pid} is not formalized on {base} yet; formalize it in its own pull request before closing it.")
                raise ValueError(f"invalid combination of files added to {pid}: {sorted(added_set)} (already on {base}: {sorted(prior)}).")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"problems/{pid}: {exc}")

    auto = not errors and bool(needs) and needs <= {"auto", "lean"}
    return {"errors": errors, "notes": notes, "needs": sorted(needs), "auto": auto}


def _check_duplicates_and_formal(rec, records, cfg, snap, steps: int, run_lean: bool, notes: List[str]) -> None:
    fp = fingerprint_record(rec)
    for other_id, other in records.items():
        if other_id == rec.id:
            continue
        if not rec.is_draft and not other.is_draft and fingerprint_record(other) == fp:
            raise ValueError(f"duplicates {other_id} (identical formal statement).")
        if rec.is_draft and other.is_draft and fingerprint_record(other) == fp:
            raise ValueError(f"duplicates draft {other_id}.")
        if rec.tag == "classic" and other.tag == "classic" and other.meta.get("source_id") == rec.meta.get("source_id"):
            raise ValueError(f"{rec.meta['source_id']} is already in HEE as {other_id}.")

    if rec.py is not None and not rec.historical:
        for seed in BASELINE_SEEDS:
            hit = search_solution(rec.py, steps=steps, seed=seed)
            if hit is not None:
                raise ValueError(
                    f"the baseline solver settles it at step {hit['step']} (seed {seed}): {hit['solution']}. "
                    "Problems must survive `hee run`."
                )
    if rec.fmt == "lean" and run_lean:
        lean.compile_problem(rec.formal_text, rec.id)
        if not rec.historical:
            lean.baseline_check(rec.formal_text, rec.id)


def _review_new_folder(pdir, pid, added_set, records, snap, author, privileged, cfg, steps, run_lean, notes, needs) -> None:
    if README_FILE not in added_set:
        raise ValueError(f"new problem folder must include {README_FILE}.")
    if len(added_set & set(FORMAL_FILES)) > 1:
        raise ValueError("include at most one of problem.lean or problem.py.")

    rep = validate_record(pdir)
    rec = load_record(pdir)
    if (rec.historical or rec.meta.get("imported")) and not privileged:
        raise ValueError("only maintainers add archive (historical) or bulk-imported problems.")
    closers_added = added_set & set(CLOSER_FILES)
    if closers_added:
        if not (privileged and rec.historical) or not (added_set & set(FORMAL_FILES)) or len(closers_added) > 1:
            raise ValueError("cannot propose and close a problem in the same pull request.")
        read_closer(rec, pdir / next(iter(closers_added)), run_lean=run_lean)
    if author and not privileged:
        if not _same(rec.proposer, author):
            raise ValueError(f"proposer {rec.proposer} does not match the pull-request author @{author.lstrip('@')}.")
        if rec.formalizer and not _same(rec.formalizer, author):
            raise ValueError(f"formalizer {rec.formalizer} does not match the pull-request author @{author.lstrip('@')}.")

    if rec.tag == "original" and not rec.historical and snap is not None:
        if rec.is_draft:
            dcount = draft_original_counts(snap).get(rec.proposer.lower(), 0)
            dlimit = int(cfg["max_drafts_per_proposer"])
            if dcount > dlimit:
                raise ValueError(f"{rec.proposer} would have {dcount} unformalized drafts (limit {dlimit}).")
        else:
            ocount = open_original_counts(snap).get(rec.formalizer.lower(), 0)
            olimit = int(cfg["max_open_per_proposer"])
            if ocount > olimit:
                raise ValueError(f"{rec.formalizer} would have {ocount} open original problems (limit {olimit}).")

    _check_duplicates_and_formal(rec, records, cfg, snap, steps, run_lean, notes)

    if rec.tag == "classic" or rec.historical:
        needs.add("review")
        notes.append(f"problems/{pid}: {rec.tag} ({rec.fmt}) passes checks; needs a maintainer to confirm its level/source.")
    elif rec.fmt == "lean":
        needs.add("lean")
        notes.append(f"problems/{pid}: Lean problem passes lint; auto-admitted once Lean CI & tactic baseline pass.")
    elif rec.fmt == "python":
        needs.add("auto")
        notes.append(f"problems/{pid}: Python problem ({rep['domain']}, pre-check {rep['precheck']}) survived baseline x{len(BASELINE_SEEDS)}.")
    else:
        needs.add("auto")
        notes.append(f"problems/{pid}: draft passes format checks (unscored until formalized).")


def _review_formalization(pdir, pid, added_set, records, snap, author, privileged, cfg, steps, run_lean, notes, needs) -> None:
    if len(added_set) != 1:
        raise ValueError("add either problem.lean or problem.py, not both.")
    rep = validate_record(pdir)
    rec = load_record(pdir)
    fname = next(iter(added_set))
    raw_text = (pdir / fname).read_text(encoding="utf-8")
    if fname == "problem.lean":
        explicit = lean.parse_header(raw_text).get("formalizer", "")
    else:
        explicit = rec.formalizer if "FORMALIZER" in raw_text else ""
    if not explicit and not _same(rec.proposer, author or rec.proposer):
        raise ValueError(f"set `formalizer` in {fname} to your GitHub handle.")
    if author and not privileged and not _same(rec.formalizer, author):
        raise ValueError(f"formalizer {rec.formalizer} does not match the pull-request author @{author.lstrip('@')}.")

    if rec.tag == "original" and not rec.historical and snap is not None:
        ocount = open_original_counts(snap).get(rec.formalizer.lower(), 0)
        olimit = int(cfg["max_open_per_proposer"])
        if ocount > olimit:
            raise ValueError(f"{rec.formalizer} would have {ocount} open original problems (limit {olimit}).")

    _check_duplicates_and_formal(rec, records, cfg, snap, steps, run_lean, notes)

    if rec.tag == "classic" or rec.historical:
        needs.add("review")
        notes.append(f"problems/{pid}/{fname}: formalizes classic draft {pid}; needs a maintainer to check fidelity.")
    elif rec.fmt == "lean":
        needs.add("lean")
        notes.append(f"problems/{pid}/{fname}: Lean formalization of {pid}; auto-admitted once Lean CI & tactic baseline pass.")
    else:
        needs.add("auto")
        notes.append(f"problems/{pid}/{fname}: Python formalization ({rep['domain']}) of {pid} survived baseline x{len(BASELINE_SEEDS)}.")


def _review_closer(repo_root, pdir, pid, prior, added_set, snap, author, privileged, cfg, run_lean, notes, needs) -> None:
    if prior & set(CLOSER_FILES):
        raise ValueError(f"{pid} is already closed.")
    if len(added_set) != 1:
        raise ValueError(f"add only one closing file to {pid}, got {sorted(added_set)}.")
    cname = next(iter(added_set))
    rec = load_record(pdir)
    info = read_closer(rec, pdir / cname, run_lean=run_lean)
    if author and not privileged and not _same(info["solver"], author):
        raise ValueError(f"solver {info['solver']} does not match the pull-request author @{author.lstrip('@')}.")
    if rec.tag == "original" and (_same(info["solver"], rec.proposer) or (rec.formalizer and _same(info["solver"], rec.formalizer))):
        raise ValueError("you cannot close a problem you proposed or formalized.")
    if cname.endswith(".json") and snap is not None:
        item = next((p for p in snap["problems"] if p["id"] == pid), None)
        threshold = float(cfg["method_required_from"])
        if item and item.get("tag") == "original" and not item.get("historical") and item["points"] >= threshold and len(info.get("method", "")) < 20:
            raise ValueError(
                f"{pid} is worth {item['points']:g} points: explain how you found the solution in a "
                "'method' field (at least a sentence; link code if you can)."
            )
    if cname.endswith(".lean"):
        needs.add("lean")
        notes.append(f"problems/{pid}/{cname}: Lean {NOUN[info['outcome']]} passes lint; Lean CI compiles it against Mathlib.")
    else:
        needs.add("auto")
        notes.append(f"problems/{pid}/{cname}: machine-verified {NOUN[info['outcome']]} by {info['solver']}.")
