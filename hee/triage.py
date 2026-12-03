"""Pull-request triage and automated admission (`.github/workflows/triage.yml`).

Security model: this code always runs from `main` and never executes untrusted code from a pull request.
`Referee` and `Lean` run in isolated read-only `pull_request` runners. Once they succeed on a pull
request's head commit:

* **Drafts**, **Lean problems and formalizations**, and **all valid closing files** (`proof.lean`,
  `disproof.lean`, `counterexample.json`, `witness.json`, `solution.py`) are merged automatically.
* **Executable problem code** (`problem.py`, `task.py`, `baseline.py`) is labeled `executable` + `needs-review`
  and waits for a maintainer: once merged it runs inside the site build and the challenger, so a person reads it first.
* **Classic problem additions / formalizations** and **framework changes** get labeled (`classic`,
  `needs-review`, `framework`) and wait for a maintainer.
* Optional AI review (`--ai-review`) can be triggered manually on any pull request.
"""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import subprocess
import tempfile
from typing import Any, Dict, List, Set, Tuple

from hee.arena import load_arena_snapshot
from hee.config import is_maintainer, load_config
from hee.formats import (
    ALL_FORMAL_FILES,
    ALLOWED_PROBLEM_FILES,
    BASELINE_FILE,
    CLOSER_FILES,
    README_FILE,
    SOLUTION_FILE,
    TASK_FILE,
    load_record,
    read_closer,
)
from hee.optimize import parse_solution_meta
from hee.sandbox import ID_RE, parse_front_matter

MARKER = "<!-- hee-triage -->"
# Formal files that are Python code executed by trusted workflows on `main` (site build, challenger) once merged.
EXECUTABLE_FILES = ("problem.py", TASK_FILE, BASELINE_FILE)


def gh(*args: str, input_text: str = "") -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True, input=input_text or None).stdout


def gh_json(path: str) -> Any:
    return json.loads(gh("api", path))


def _fetch(repo: str, path: str, sha: str) -> str:
    data = json.loads(gh("api", f"repos/{repo}/contents/{path}?ref={sha}"))
    return base64.b64decode(data["content"]).decode("utf-8")


def _same(a: str, b: str) -> bool:
    return a.lstrip("@").lower() == b.lstrip("@").lower()


def verify_machine_closing(repo_root: Path, pid: str, cname: str, text: str, author: str) -> Tuple[bool, str]:
    """Verify a submitted Python closing JSON (`counterexample.json` or `witness.json`) against `main`."""
    pdir = repo_root / "problems" / pid
    if not pdir.is_dir():
        return False, f"{pid} is not a problem on main."
    rec = load_record(pdir)
    if rec.is_draft:
        return False, f"{pid} is still an unformalized draft."
    if rec.closing_files():
        return False, f"{pid} is already closed."
    cfg = load_config(repo_root)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp) / cname
        tmp_path.write_text(text, encoding="utf-8")
        try:
            info = read_closer(rec, tmp_path)
        except Exception as exc:  # noqa: BLE001
            return False, f"{pid}/{cname}: {exc}"
    if not _same(info["solver"], author) and not is_maintainer(cfg, author):
        return False, f"solver {info['solver']} must be the pull-request author @{author}."
    if rec.tag == "original" and (_same(info["solver"], rec.proposer) or (rec.formalizer and _same(info["solver"], rec.formalizer))):
        return False, "you cannot close a problem you proposed or formalized."
    snap = load_arena_snapshot(repo_root)
    item = next((p for p in snap["problems"] if p["id"] == pid), None)
    threshold = float(cfg["method_required_from"])
    if item and item.get("tag") == "original" and not item.get("historical") and item["points"] >= threshold and len(info.get("method", "")) < 20:
        return False, f"{pid} is worth {item['points']:g} points; add a 'method' field explaining how you found it."
    return True, f"{pid}/{cname}: verified {info['outcome']} by {info['solver']}."


def verify_optimize_closing_static(repo_root: Path, pid: str, cname: str, text: str, author: str) -> Tuple[bool, str]:
    """Pure AST/metadata checks on `solution.py` without executing untrusted PR code (`Referee` benchmarks it)."""
    pdir = repo_root / "problems" / pid
    if not pdir.is_dir():
        return False, f"{pid} is not a problem on main."
    rec = load_record(pdir)
    if rec.fmt != "optimize":
        return False, f"{pid} is not an optimization problem."
    if rec.closing_files():
        return False, f"{pid} is already closed."
    if rec.runtime == "gpu":
        return False, f"{pid} uses `runtime: gpu` and requires maintainer verification."
    try:
        meta = parse_solution_meta(text, f"{pid}/{cname}", rec.historical)
    except Exception as exc:  # noqa: BLE001
        return False, f"{pid}/{cname}: {exc}"
    cfg = load_config(repo_root)
    if not _same(meta["solver"], author) and not is_maintainer(cfg, author):
        return False, f"solver {meta['solver']} must be the pull-request author @{author}."
    if rec.tag == "original" and (_same(meta["solver"], rec.proposer) or (rec.formalizer and _same(meta["solver"], rec.formalizer))):
        return False, "you cannot close a problem you proposed or formalized."
    snap = load_arena_snapshot(repo_root)
    item = next((p for p in snap["problems"] if p["id"] == pid), None)
    threshold = float(cfg["method_required_from"])
    if item and item.get("tag") == "original" and not item.get("historical") and item["points"] >= threshold and len(meta.get("method", "")) < 20:
        return False, f"{pid} is worth {item['points']:g} points; add a `METHOD` string explaining how you solved it."
    return True, f"{pid}/{cname}: static checks passed for {meta['solver']}."


def _classify_pr_files(
    repo_root: Path, repo: str, sha: str, files: List[Dict[str, Any]], author: str = ""
) -> Tuple[Set[str], bool, bool]:
    """Return `(labels, eligible_for_automerge, needs_lean_ci)` without executing any PR code."""
    labels: Set[str] = set()
    eligible = 0 < len(files) < 100
    if len(files) >= 100:
        labels.add("needs-review")
    needs_lean = False

    for f in files:
        path, status = f["filename"], f["status"]
        if path.endswith(".lean"):
            needs_lean = True
        if not path.startswith("problems/"):
            labels.add("framework")
            eligible = False
            continue
        parts = Path(path).parts
        if status != "added" or len(parts) != 3 or not ID_RE.match(parts[1]) or parts[2] not in ALLOWED_PROBLEM_FILES:
            labels.add("needs-review")
            eligible = False
            continue
        pid, fname = parts[1], parts[2]
        if fname == README_FILE:
            raw, _ = parse_front_matter(_fetch(repo, path, sha))
            if raw.get("tag") == "classic" or raw.get("historical", "").lower() in ("true", "1", "yes"):
                labels.add("classic")
                labels.add("needs-review")
                eligible = False
            else:
                labels.add("draft")
            if raw.get("runtime", "").strip().lower() == "gpu":
                labels.add("gpu")
                labels.add("needs-review")
                eligible = False
        elif fname in ALL_FORMAL_FILES:
            if fname in (TASK_FILE, BASELINE_FILE):
                labels.add("optimize")
            else:
                labels.add("lean" if fname.endswith(".lean") else "python")
            labels.discard("draft")
            if fname in EXECUTABLE_FILES:
                labels.add("executable")
                labels.add("needs-review")
                eligible = False
            main_dir = repo_root / "problems" / pid
            if main_dir.is_dir():
                mrec = load_record(main_dir, include_formal=False)
                if mrec.tag == "classic" or mrec.historical:
                    labels.add("classic")
                    labels.add("needs-review")
                    eligible = False
                if mrec.runtime == "gpu":
                    labels.add("gpu")
                    labels.add("needs-review")
                    eligible = False
                # A Lean restatement added to an existing Python problem requires maintainer fidelity review.
                if fname == "problem.lean" and (main_dir / "problem.py").is_file():
                    labels.add("needs-review")
                    eligible = False
        elif fname in CLOSER_FILES:
            labels.add("solution")
            main_dir = repo_root / "problems" / pid
            if not main_dir.is_dir():
                labels.add("needs-review")
                eligible = False
            elif fname == SOLUTION_FILE:
                if load_record(main_dir, include_formal=False).runtime == "gpu":
                    labels.add("gpu")
                    labels.add("needs-review")
                    eligible = False
                elif eligible and author:
                    ok, _ = verify_optimize_closing_static(repo_root, pid, fname, _fetch(repo, path, sha), author)
                    if not ok:
                        eligible = False
            elif fname.endswith(".json") and eligible and author:
                ok, _ = verify_machine_closing(repo_root, pid, fname, _fetch(repo, path, sha), author)
                if not ok:
                    eligible = False
            elif fname.endswith(".lean"):
                mrec_full = load_record(main_dir)
                if mrec_full.is_draft or mrec_full.closing_files():
                    eligible = False
    return labels, eligible, needs_lean


def _checks_passed(repo: str, sha: str, needs_lean: bool) -> bool:
    data = gh_json(f"repos/{repo}/commits/{sha}/check-runs?per_page=100")
    latest: Dict[str, Dict[str, Any]] = {}
    for r in sorted(data.get("check_runs", []), key=lambda x: int(x.get("id", 0))):
        if r.get("name"):
            latest[r["name"]] = r

    def ok(name: str) -> bool:
        run = latest.get(name)
        return bool(run and run.get("status") == "completed" and run.get("conclusion") == "success")

    return ok("referee") and (not needs_lean or ok("lean"))


def _apply_labels(repo: str, number: int, labels: Set[str]) -> None:
    for label in sorted(labels):
        try:
            gh("pr", "edit", str(number), "--repo", repo, "--add-label", label)
        except subprocess.CalledProcessError:
            gh("label", "create", label, "--repo", repo, "--force")
            gh("pr", "edit", str(number), "--repo", repo, "--add-label", label)


def triage(repo_root: Path, repo: str, number: int, ai_review: bool = False) -> Dict[str, Any]:
    pr = gh_json(f"repos/{repo}/pulls/{number}")
    if pr.get("state") != "open" or pr.get("draft"):
        return {"pr": number, "merged": False, "skipped": True}
    author, sha = pr["user"]["login"], pr["head"]["sha"]
    files = gh_json(f"repos/{repo}/pulls/{number}/files?per_page=100")
    labels, eligible, needs_lean = _classify_pr_files(repo_root, repo, sha, files, author=author)
    _apply_labels(repo, number, labels)

    result: Dict[str, Any] = {
        "pr": number, "author": author, "eligible": eligible, "needs_lean": needs_lean,
        "labels": sorted(labels), "merged": False,
    }

    if eligible and _checks_passed(repo, sha, needs_lean):
        gh("pr", "merge", str(number), "--repo", repo, "--squash", "--delete-branch=false")
        result["merged"] = True
        gh("pr", "comment", str(number), "--repo", repo, "--body", MARKER + "\n✅ Passed automated checks and merged.")
        return result

    if ai_review:
        from hee.llm_review import level_disputed, render, review_text

        cfg = load_config(repo_root)
        model = cfg["llm_review"].get("model") or "gpt-5.5"
        by_pid: Dict[str, Dict[str, str]] = {}
        for f in files:
            parts = Path(f["filename"]).parts
            if len(parts) == 3 and parts[0] == "problems" and ID_RE.match(parts[1]):
                by_pid.setdefault(parts[1], {})[parts[2]] = _fetch(repo, f["filename"], sha)
        reviews = []
        for pid, fmap in list(by_pid.items())[: int(cfg["llm_review"].get("max_per_pr", 3))]:
            readme_txt = fmap.get(README_FILE) or (
                (repo_root / "problems" / pid / README_FILE).read_text(encoding="utf-8")
                if (repo_root / "problems" / pid / README_FILE).is_file() else ""
            )
            fname = (
                "problem.lean" if "problem.lean" in fmap
                else ("problem.py" if "problem.py" in fmap else (TASK_FILE if TASK_FILE in fmap else ""))
            )
            ftext = fmap.get(fname, "")
            if fname == TASK_FILE and BASELINE_FILE in fmap:
                ftext = ftext + f"\n\n# --- {BASELINE_FILE} ---\n" + fmap[BASELINE_FILE]
            reviews.append(review_text(repo_root, pid, readme_txt, fname, ftext, model))
        if reviews:
            if level_disputed(reviews):
                _apply_labels(repo, number, {"level-disputed"})
            gh("pr", "comment", str(number), "--repo", repo, "--body", (MARKER + "\n" + render(reviews, model))[:60000])
    return result


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="python -m hee.triage")
    parser.add_argument("action", choices=["triage", "automerge"])
    parser.add_argument("--pr", type=int, default=0, help="Pull-request number (0: resolve from --sha)")
    parser.add_argument("--sha", default="", help="Head commit SHA from workflow_run")
    parser.add_argument("--ai-review", action="store_true")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    args = parser.parse_args()

    pr_num = args.pr
    if not pr_num and args.sha:
        pulls = gh_json(f"repos/{args.repo}/commits/{args.sha}/pulls")
        open_prs = [p["number"] for p in pulls if p.get("state") == "open"]
        if not open_prs:
            all_open = gh_json(f"repos/{args.repo}/pulls?state=open&per_page=100")
            open_prs = [p["number"] for p in all_open if (p.get("head") or {}).get("sha") == args.sha]
        if not open_prs:
            print(json.dumps({"merged": False, "skipped": "no open PR for sha"}))
            return 0
        pr_num = open_prs[0]

    print(json.dumps(triage(Path.cwd(), args.repo, pr_num, ai_review=args.ai_review), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
