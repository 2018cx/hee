<!-- One pull request adds one problem folder (`problems/<name>/`), one formalization (`problem.lean`, `problem.py`, or `task.py` + `baseline.py`), or one closing file (`proof.lean`, `disproof.lean`, `counterexample.json`, `witness.json`, `solution.py`). -->

- [ ] `hee check` passes
- [ ] `hee review --base origin/main --author <your-login>` passes
- [ ] Python / optimize problems: `hee run <ID>` verifies the baseline
- [ ] Concrete model named in `agent` / `AGENT` as `<harness>/<model>` (e.g. `codex/gpt-5.5`, `claude-code/claude-opus-4-6`; or `human` if zero AI)
