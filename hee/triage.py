"""Pull-request triage for `.github/workflows/triage.yml` (runs on `pull_request_target`).

Security model: this code always runs from `main`. It never checks out or executes anything from the pull
request. Submitted files are fetched through the GitHub API and treated as data:

* machine-checkable closing files (Python counterexamples / witnesses) are JSON, verified against the
  problem file already on `main`; if valid, the pull request is merged automatically;
* everything else gets labels (`needs-review`, `needs-verification`, `lean-proof`, `framework`) and an AI
  pre-review comment, and waits for a maintainer.

Model calls are rationed: a file is pre-reviewed once per content (blob SHA), and at most
`llm_review.max_per_pr` times per pull request.
"""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from typing import Any, Dict, List, Tuple

from hee.arena import load_arena_snapshot
from hee.config import is_maintainer, load_config
from hee.formats import closing_suffix, is_problem_path, load_record, problem_files, read_closer, stem_of

MARKER = "<!-- hee-triage -->"
REVIEWED_RE = re.compile(r"<!-- hee-reviewed:([0-9a-f]{40}) -->")


def gh(*args: str, input_text: str = "") -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True, input=input_text or None).stdout


def gh_json(path: str) -> Any:
    return json.loads(gh("api", path))


def _fetch(repo: str, path: str, sha: str) -> str:
    data = json.loads(gh("api", f"repos/{repo}/contents/{path}?ref={sha}"))
    return base64.b64decode(data["content"]).decode("utf-8")


def _reviewed_blobs(repo: str, number: int) -> List[str]:
    """Blob SHAs the bot already pre-reviewed on this pull request (one marker per reviewed file)."""
    comments = gh_json(f"repos/{repo}/issues/{number}/comments?per_page=100")
    bot = [c.get("body") or "" for c in comments if (c.get("user") or {}).get("type") == "Bot" and MARKER in (c.get("body") or "")]
    return REVIEWED_RE.findall("\n".join(bot))


def _same(a: str, b: str) -> bool:
    return a.lstrip("@").lower() == b.lstrip("@").lower()


def verify_machine_closing(repo_root: Path, name: str, text: str, author: str) -> Tuple[bool, str]:
    """Check a submitted Python closing JSON against main. Returns (ok, message)."""
    stem = stem_of(name)
    target = next((p for p in problem_files(repo_root) if p.stem == stem), None)
    if target is None:
        return False, f"{stem} is not a problem on main."
    rec = load_record(target)
    if rec.closing_files():
        return False, f"{stem} is already closed."
    cfg = load_config(repo_root)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp) / name
        tmp_path.write_text(text, encoding="utf-8")
        try:
            info = read_closer(rec, tmp_path)
        except Exception as exc:  # noqa: BLE001
            return False, f"{name}: {exc}"
    if not _same(info["solver"], author) and not is_maintainer(cfg, author):
        return False, f"solver {info['solver']} must be the pull-request author @{author}."
    if rec.tag == "original" and _same(info["solver"], rec.proposer):
        return False, "you cannot close your own problem."
    snap = load_arena_snapshot(repo_root)
    item = next((p for p in snap["problems"] if p["id"] == stem), None)
    threshold = float(cfg["method_required_from"])
    if item and item.get("tag") == "original" and not item.get("historical") and item["points"] >= threshold and len(info.get("method", "")) < 20:
        return False, f"{stem} is worth {item['points']:g} points; add a 'method' field explaining how you found it."
    return True, f"{name}: verified {info['outcome']} of {stem} by {info['solver']}."


def triage(repo_root: Path, repo: str, number: int) -> Dict[str, Any]:
    pr = gh_json(f"repos/{repo}/pulls/{number}")
    author, sha = pr["user"]["login"], pr["head"]["sha"]
    files = gh_json(f"repos/{repo}/pulls/{number}/files?per_page=100")
    names = [f["filename"] for f in files]
    cfg = load_config(repo_root)

    labels: List[str] = []
    machine: List[Dict[str, Any]] = []
    to_review: List[Tuple[str, str, str]] = []
    for f in files:
        path, status = f["filename"], f["status"]
        name = path.rsplit("/", 1)[-1]
        if not path.startswith("problems/"):
            labels.append("framework")
            continue
        suffix = closing_suffix(name)
        if status != "added":
            labels.append("needs-review")
        elif suffix in (".disproof.json", ".proof.json"):
            machine.append(f)
        elif suffix in (".proof.lean", ".disproof.lean"):
            labels.append("lean-proof")
        elif suffix in (".proof.md", ".disproof.md"):
            labels.append("needs-verification")
            to_review.append((path, name, f.get("sha", "")))
        elif is_problem_path(Path(path)):
            labels.append("needs-review")
            to_review.append((path, name, f.get("sha", "")))

    result: Dict[str, Any] = {"pr": number, "author": author, "files": names, "merged": False, "messages": []}
    if machine and len(machine) == len(files):
        oks = []
        for f in machine:
            name = f["filename"].rsplit("/", 1)[-1]
            ok, msg = verify_machine_closing(repo_root, name, _fetch(repo, f["filename"], sha), author)
            oks.append(ok)
            result["messages"].append(msg)
        if all(oks):
            gh("pr", "merge", str(number), "--repo", repo, "--squash", "--delete-branch=false")
            result["merged"] = True
            body = MARKER + "\n✅ Machine-verified and merged automatically.\n\n" + "\n".join(f"- {m}" for m in result["messages"])
            gh("pr", "comment", str(number), "--repo", repo, "--body", body)
            return result
        labels.append("needs-changes")

    if to_review:
        from hee.llm_review import level_disputed, render, review_text

        model = cfg["llm_review"].get("model") or "gpt-5.5"
        done = _reviewed_blobs(repo, number)
        left = max(0, int(cfg["llm_review"].get("max_per_pr", 3)) - len(done))
        reviews, markers = [], []
        for path, name, blob in to_review:
            if blob and blob in done:
                continue  # same content was already pre-reviewed
            if left <= 0:
                result["messages"].append(f"AI pre-review skipped for `{name}` (limit per pull request reached).")
                continue
            left -= 1
            try:
                reviews.append(review_text(repo_root, name, _fetch(repo, path, sha), model))
                if blob:
                    markers.append(f"<!-- hee-reviewed:{blob} -->")
            except Exception as exc:  # noqa: BLE001
                reviews.append({"file": name, "error": str(exc)[:300]})
        if reviews:
            result["messages"].append(render(reviews, model) + "\n" + "\n".join(markers))
            if level_disputed(reviews):
                labels.append("level-disputed")
    elif machine:
        result["messages"] = ["❌ Machine verification failed:"] + [f"- {m}" for m in result["messages"]]

    labels = sorted(set(labels))
    for label in labels:
        try:
            gh("pr", "edit", str(number), "--repo", repo, "--add-label", label)
        except subprocess.CalledProcessError:
            gh("label", "create", label, "--repo", repo, "--force")
            gh("pr", "edit", str(number), "--repo", repo, "--add-label", label)
    if result["messages"]:
        needs = {
            "needs-review": "a maintainer approves new problems",
            "needs-verification": "two verifiers (or a maintainer) check the proof",
            "lean-proof": "merged once the Lean job compiles it",
            "framework": "a maintainer reviews framework changes",
            "level-disputed": "a maintainer settles the difficulty level of the classic problem",
        }
        waiting = "; ".join(needs[label] for label in labels if label in needs)
        body = MARKER + "\n" + "\n".join(result["messages"]) + (f"\n\n**Next:** {waiting}." if waiting else "")
        gh("pr", "comment", str(number), "--repo", repo, "--body", body[:60000])
    result["labels"] = labels
    return result


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="python -m hee.triage")
    parser.add_argument("action", choices=["triage"])
    parser.add_argument("--pr", type=int, required=True)
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    args = parser.parse_args()
    print(json.dumps(triage(Path.cwd(), args.repo, args.pr), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
